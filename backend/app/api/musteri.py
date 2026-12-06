from decimal import Decimal
from typing import Optional, Union
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Response, status

from app.core.exceptions import AppException
from app.schemas import OrderResponse
from app.schemas.musteri import (
    MasaAcmaBeklemeCevap,
    MasaAcmaIstekDurumuCevap,
    HesapIstegiCevap,
    MusteriKategoriCevap,
    MusteriOturumBilgisiCevap,
    MusteriOturumuCevap,
    MusteriSiparisTakipCevap,
    MusteriUrunCevap,
    SepetCevap,
    SepetKalemiDegistirIste,
    SepetKalemiYazIste,
    SiparisKalemiTakipCevap,
)
from app.services import OrderService
from app.services.musteri import MusteriBaglami, MusteriService
from app.api.dependencies import (
    get_garson_service,
    get_musteri_service,
    get_order_service,
)
from app.schemas.garson import (
    MusteriSiparisDegisiklikIstegiCevap,
    SiparisDegisiklikIstegiYazIste,
)
from app.services.garson import GarsonService


router = APIRouter(prefix="/musteri", tags=["QR müşteri"])


def _siparis_kalemi_tutari(kalem) -> Decimal:
    secenek_toplami = sum(
        (secenek.ek_fiyat for secenek in kalem.secenekler),
        Decimal("0"),
    )
    return (kalem.birim_fiyat + secenek_toplami) * kalem.adet


def _siparis_tutari(siparis) -> Decimal:
    if siparis.durum == "IPTAL":
        return Decimal("0")
    return sum(
        (
            _siparis_kalemi_tutari(kalem)
            for kalem in siparis.kalemler
            if kalem.durum != "IPTAL"
        ),
        Decimal("0"),
    )


async def musteri_baglamini_getir(
    musteri_anahtari: Optional[str] = Header(
        default=None,
        alias="X-Musteri-Oturum",
    ),
    service: MusteriService = Depends(get_musteri_service),
) -> MusteriBaglami:
    if not musteri_anahtari:
        raise AppException("Müşteri oturum anahtarı gerekli.", 401)
    return await service.musteri_baglamini_getir(musteri_anahtari)


@router.get(
    "/kategoriler",
    response_model=list[MusteriKategoriCevap],
)
async def kategorileri_listele(
    service: MusteriService = Depends(get_musteri_service),
) -> list[dict[str, object]]:
    return [
        {
            "id": kategori.id,
            "ad": kategori.ad,
            "sira": kategori.sira,
        }
        for kategori in await service.kategorileri_listele()
    ]


@router.get(
    "/kategoriler/{kategori_id}/urunler",
    response_model=list[MusteriUrunCevap],
)
async def kategori_urunlerini_listele(
    kategori_id: UUID,
    service: MusteriService = Depends(get_musteri_service),
) -> list[dict[str, object]]:
    return await service.urunleri_listele(kategori_id)


@router.post(
    "/qr/{qr_token}/oturum",
    response_model=Union[MusteriOturumuCevap, MasaAcmaBeklemeCevap],
    status_code=status.HTTP_201_CREATED,
)
async def qr_koduyla_masaya_giris_yap(
    qr_token: str,
    response: Response,
    istek_id: Optional[UUID] = None,
    service: MusteriService = Depends(get_musteri_service),
) -> Union[MusteriOturumuCevap, MasaAcmaBeklemeCevap]:
    istek, oturum = await service.qr_kodundan_masa_oturumuna_al(
        qr_token,
        istek_id,
    )
    if istek is not None:
        response.status_code = status.HTTP_202_ACCEPTED
        return MasaAcmaBeklemeCevap(
            istek_id=istek.id,
            mesaj="Masa açma isteğiniz personele iletildi.",
        )
    if oturum is None:
        raise AppException("Müşteri oturumu oluşturulamadı.", 500)
    return MusteriOturumuCevap(**oturum)


@router.get(
    "/masa-acilma-istekleri/{istek_id}",
    response_model=MasaAcmaIstekDurumuCevap,
)
async def masa_acilma_istegini_sorgula(
    istek_id: UUID,
    service: MusteriService = Depends(get_musteri_service),
) -> MasaAcmaIstekDurumuCevap:
    istek = await service.masa_acma_istegini_getir(istek_id)
    return MasaAcmaIstekDurumuCevap(
        id=istek.id,
        masa_id=istek.masa_id,
        durum=istek.durum,
    )


@router.get(
    "/oturum",
    response_model=MusteriOturumBilgisiCevap,
)
async def mevcut_musteri_oturumunu_getir(
    baglam: MusteriBaglami = Depends(musteri_baglamini_getir),
    service: MusteriService = Depends(get_musteri_service),
) -> dict[str, object]:
    masa = baglam.oturum.masa_oturumu.masa
    hesap_ozeti = await service.masa_hesap_ozetini_getir(baglam)
    return {
        "masa_id": masa.id,
        "masa_numarasi": masa.numara,
        "masa_adi": masa.ad,
        "sepet": service.sepet_cevabini_hazirla(baglam.sepet),
        "hesap_istendi": await service.hesap_istegi_bekliyor(baglam),
        **hesap_ozeti,
    }


@router.get("/sepet", response_model=SepetCevap)
async def sepeti_getir(
    baglam: MusteriBaglami = Depends(musteri_baglamini_getir),
    service: MusteriService = Depends(get_musteri_service),
) -> dict[str, object]:
    return service.sepet_cevabini_hazirla(baglam.sepet)


@router.post(
    "/sepet/kalemleri",
    response_model=SepetCevap,
    status_code=status.HTTP_201_CREATED,
)
async def sepet_kalemini_ekle(
    istek: SepetKalemiYazIste,
    baglam: MusteriBaglami = Depends(musteri_baglamini_getir),
    service: MusteriService = Depends(get_musteri_service),
) -> dict[str, object]:
    sepet = await service.sepet_kalemini_ekle(
        baglam=baglam,
        urun_id=istek.urun_id,
        adet=istek.adet,
        musteri_notu=istek.musteri_notu,
        urun_secenegi_idleri=istek.urun_secenegi_idleri,
    )
    return service.sepet_cevabini_hazirla(sepet)


@router.patch(
    "/sepet/kalemleri/{kalem_id}",
    response_model=SepetCevap,
)
async def sepet_kalemini_guncelle(
    kalem_id: UUID,
    istek: SepetKalemiDegistirIste,
    baglam: MusteriBaglami = Depends(musteri_baglamini_getir),
    service: MusteriService = Depends(get_musteri_service),
) -> dict[str, object]:
    sepet = await service.sepet_kalemini_guncelle(
        baglam,
        kalem_id,
        istek.model_dump(exclude_unset=True),
    )
    return service.sepet_cevabini_hazirla(sepet)


@router.delete(
    "/sepet/kalemleri/{kalem_id}",
    response_model=SepetCevap,
)
async def sepet_kalemini_sil(
    kalem_id: UUID,
    baglam: MusteriBaglami = Depends(musteri_baglamini_getir),
    service: MusteriService = Depends(get_musteri_service),
) -> dict[str, object]:
    sepet = await service.sepet_kalemini_sil(baglam, kalem_id)
    return service.sepet_cevabini_hazirla(sepet)


@router.post(
    "/sepet/odeme",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def sepeti_siparise_donustur(
    baglam: MusteriBaglami = Depends(musteri_baglamini_getir),
    order_service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    siparis = await order_service.sepetten_siparis_olustur(
        baglam.sepet.id
    )
    return OrderResponse.model_validate(siparis)


@router.get(
    "/siparisler",
    response_model=list[MusteriSiparisTakipCevap],
)
async def musteri_siparislerini_listele(
    baglam: MusteriBaglami = Depends(musteri_baglamini_getir),
    service: MusteriService = Depends(get_musteri_service),
) -> list[MusteriSiparisTakipCevap]:
    siparisler = await service.siparisleri_listele(baglam)
    degisiklik_durumlari = await GarsonService(
        service.session,
    ).musteri_degisim_isteklerini_getir(baglam.oturum.id)
    return [
        MusteriSiparisTakipCevap(
            id=siparis.id,
            kaynak=siparis.kaynak,
            durum=siparis.durum,
            musteri_degistirebilir_mi=(
                siparis.musteri_oturum_id == baglam.oturum.id
            ),
            olusturma_tarihi=siparis.olusturma_tarihi,
            toplam=_siparis_tutari(siparis),
            degisiklik_istegi_durumu=degisiklik_durumlari.get(siparis.id),
            kalemler=[
                SiparisKalemiTakipCevap(
                    id=kalem.id,
                    urun_adi=kalem.urun_adi,
                    birim_fiyat=kalem.birim_fiyat,
                    satir_toplami=(
                        _siparis_kalemi_tutari(kalem)
                        if siparis.durum != "IPTAL" and kalem.durum != "IPTAL"
                        else Decimal("0")
                    ),
                    adet=kalem.adet,
                    musteri_notu=kalem.musteri_notu,
                    durum=kalem.durum,
                    degisiklikler=[
                        {
                            "id": istek.id,
                            "aciklama": istek.aciklama,
                            "durum": istek.durum,
                        }
                        for istek in kalem.degisiklik_istekleri
                        if istek.durum in {"BEKLIYOR", "KABUL_EDILDI"}
                    ],
                    secenekler=[
                        {
                            "urun_secenegi_id": secenek.urun_secenegi_id,
                            "ad": secenek.secenek_adi,
                            "ek_fiyat": secenek.ek_fiyat,
                        }
                        for secenek in kalem.secenekler
                    ],
                )
                for kalem in siparis.kalemler
            ],
        )
        for siparis in siparisler
    ]


@router.post(
    "/siparisler/{siparis_id}/degisiklik-istekleri",
    response_model=MusteriSiparisDegisiklikIstegiCevap,
    status_code=status.HTTP_201_CREATED,
)
async def siparis_degisiklik_istegi_olustur(
    siparis_id: UUID,
    istek: SiparisDegisiklikIstegiYazIste,
    baglam: MusteriBaglami = Depends(musteri_baglamini_getir),
    service: GarsonService = Depends(get_garson_service),
) -> dict[str, object]:
    return await service.musteri_degisim_istegi_olustur(
        siparis_id,
        istek.siparis_kalemi_id,
        baglam.oturum.id,
        istek.aciklama,
    )


@router.post(
    "/hesap-istegi",
    response_model=HesapIstegiCevap,
    status_code=status.HTTP_201_CREATED,
)
async def musteri_hesap_istegi_olustur(
    baglam: MusteriBaglami = Depends(musteri_baglamini_getir),
    service: MusteriService = Depends(get_musteri_service),
) -> HesapIstegiCevap:
    istek = await service.hesap_istegi_olustur(baglam)
    return HesapIstegiCevap(
        id=istek.id,
        durum=istek.durum,
        talep_tarihi=istek.talep_tarihi,
        **(await service.masa_hesap_ozetini_getir(baglam)),
    )
