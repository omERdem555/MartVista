from uuid import UUID

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import (
    get_musteri_service,
    get_yonetim_service,
    gerektir_roller,
)
from app.db.session import get_db_session
from app.core.urun_gorselleri import UrunGorselDeposu
from app.models import (
    Category,
    Kullanici,
    PreparationStation,
    Product,
    Rol,
    Table,
    UrunSecenegi,
)
from app.schemas.kimlik import KullaniciCevap
from app.schemas.musteri import (
    MasaAcmaKarariIste,
    MasaAcmaIstekYonetimCevap,
)
from app.schemas.yonetim import (
    HazirlamaIstasyonuGirdisi,
    HazirlamaIstasyonuGuncelleIste,
    HazirlamaIstasyonuOlusturIste,
    KategoriGirdisi,
    KategoriGuncelleIste,
    KategoriOlusturIste,
    MasaGirdisi,
    MasaQrBaglantisiCevap,
    MasaGuncelleIste,
    MasaOlusturIste,
    RolYonetimGirdisi,
    SistemEtkinligiCevap,
    UrunGirdisi,
    UrunGuncelleIste,
    UrunOlusturIste,
    UrunSecenegiGirdisi,
    UrunSecenegiGuncelleIste,
    UrunSecenegiOlusturIste,
    VarlikDurumuGuncelleIste,
)
from app.models import SistemEtkinligi
from app.services.yonetim import YonetimService
from app.services.musteri import MusteriService


router = APIRouter(prefix="/yonetim", tags=["Yönetim"])
_okuma_yetkisi = Depends(gerektir_roller("YONETICI", "MUDUR"))
_yazma_yetkisi = Depends(gerektir_roller("YONETICI"))
_urun_gorsel_deposu = UrunGorselDeposu()


@router.get(
    "/kategoriler",
    response_model=list[KategoriGirdisi],
    dependencies=[_okuma_yetkisi],
)
async def kategorileri_listele(
    pasifleri_goster: bool = False,
    service: YonetimService = Depends(get_yonetim_service),
) -> list[Category]:
    return await service.kategorileri_listele(pasifleri_goster)


@router.post(
    "/kategoriler",
    response_model=KategoriGirdisi,
    status_code=status.HTTP_201_CREATED,
    dependencies=[_yazma_yetkisi],
)
async def kategori_olustur(
    istek: KategoriOlusturIste,
    service: YonetimService = Depends(get_yonetim_service),
) -> Category:
    return await service.kategori_olustur(
        istek.ad,
        istek.sira,
        istek.aktif_mi,
    )


@router.patch(
    "/kategoriler/{kategori_id}",
    response_model=KategoriGirdisi,
    dependencies=[_yazma_yetkisi],
)
async def kategori_guncelle(
    kategori_id: UUID,
    istek: KategoriGuncelleIste,
    service: YonetimService = Depends(get_yonetim_service),
) -> Category:
    return await service.kategori_guncelle(
        kategori_id,
        istek.model_dump(exclude_unset=True),
    )


@router.delete(
    "/kategoriler/{kategori_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[_yazma_yetkisi],
)
async def kategori_arsivle(
    kategori_id: UUID,
    service: YonetimService = Depends(get_yonetim_service),
) -> Response:
    await service.kategori_arsivle(kategori_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/urunler",
    response_model=list[UrunGirdisi],
    dependencies=[_okuma_yetkisi],
)
async def urunleri_listele(
    pasifleri_goster: bool = False,
    service: YonetimService = Depends(get_yonetim_service),
) -> list[Product]:
    return await service.urunleri_listele(pasifleri_goster)


@router.post(
    "/urunler",
    response_model=UrunGirdisi,
    status_code=status.HTTP_201_CREATED,
    dependencies=[_yazma_yetkisi],
)
async def urun_olustur(
    istek: UrunOlusturIste,
    service: YonetimService = Depends(get_yonetim_service),
) -> Product:
    return await service.urun_olustur(istek.model_dump())


@router.patch(
    "/urunler/{urun_id}",
    response_model=UrunGirdisi,
    dependencies=[_yazma_yetkisi],
)
async def urun_guncelle(
    urun_id: UUID,
    istek: UrunGuncelleIste,
    service: YonetimService = Depends(get_yonetim_service),
) -> Product:
    return await service.urun_guncelle(
        urun_id,
        istek.model_dump(exclude_unset=True),
    )


@router.post(
    "/urunler/{urun_id}/gorsel",
    response_model=UrunGirdisi,
    dependencies=[_yazma_yetkisi],
)
async def urun_gorselini_yukle(
    urun_id: UUID,
    gorsel: UploadFile = File(...),
    service: YonetimService = Depends(get_yonetim_service),
) -> Product:
    dosya_adi, gorsel_yolu = await _urun_gorsel_deposu.kaydet(gorsel)
    try:
        return await service.urun_gorselini_guncelle(
            urun_id,
            gorsel_yolu,
        )
    except Exception:
        await _urun_gorsel_deposu.sil(dosya_adi)
        raise
    finally:
        await gorsel.close()


@router.delete(
    "/urunler/{urun_id}/gorsel",
    response_model=UrunGirdisi,
    dependencies=[_yazma_yetkisi],
)
async def urun_gorselini_kaldir(
    urun_id: UUID,
    service: YonetimService = Depends(get_yonetim_service),
) -> Product:
    return await service.urun_gorselini_guncelle(urun_id, None)


@router.get(
    "/etkinlikler",
    response_model=list[SistemEtkinligiCevap],
    dependencies=[Depends(gerektir_roller("YONETICI", "MUDUR"))],
)
async def sistem_etkinliklerini_listele(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> list[SistemEtkinligi]:
    sorgu = select(SistemEtkinligi).order_by(
        SistemEtkinligi.olusturma_tarihi.desc()
    )
    if getattr(request.state, "aktif_rol", None) == "MUDUR":
        sorgu = sorgu.where(
            SistemEtkinligi.istasyon.in_(
                ("MUDUR", "GARSON", "BAR", "MUTFAK", "KASA")
            )
        )
    sorgu = sorgu.limit(200)
    sonuc = await session.execute(sorgu)
    return list(sonuc.scalars().all())


@router.delete(
    "/urunler/{urun_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[_yazma_yetkisi],
)
async def urun_arsivle(
    urun_id: UUID,
    service: YonetimService = Depends(get_yonetim_service),
) -> Response:
    await service.urun_arsivle(urun_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/urun-secenekleri",
    response_model=list[UrunSecenegiGirdisi],
    dependencies=[_okuma_yetkisi],
)
async def urun_seceneklerini_listele(
    pasifleri_goster: bool = False,
    service: YonetimService = Depends(get_yonetim_service),
) -> list[UrunSecenegi]:
    return await service.urun_seceneklerini_listele(pasifleri_goster)


@router.post(
    "/urun-secenekleri",
    response_model=UrunSecenegiGirdisi,
    status_code=status.HTTP_201_CREATED,
    dependencies=[_yazma_yetkisi],
)
async def urun_secenegi_olustur(
    istek: UrunSecenegiOlusturIste,
    service: YonetimService = Depends(get_yonetim_service),
) -> UrunSecenegi:
    return await service.urun_secenegi_olustur(istek.model_dump())


@router.patch(
    "/urun-secenekleri/{secenek_id}",
    response_model=UrunSecenegiGirdisi,
    dependencies=[_yazma_yetkisi],
)
async def urun_secenegi_guncelle(
    secenek_id: UUID,
    istek: UrunSecenegiGuncelleIste,
    service: YonetimService = Depends(get_yonetim_service),
) -> UrunSecenegi:
    return await service.urun_secenegi_guncelle(
        secenek_id,
        istek.model_dump(exclude_unset=True),
    )


@router.delete(
    "/urun-secenekleri/{secenek_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[_yazma_yetkisi],
)
async def urun_secenegi_arsivle(
    secenek_id: UUID,
    service: YonetimService = Depends(get_yonetim_service),
) -> Response:
    await service.urun_secenegi_arsivle(secenek_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/hazirlama-istasyonlari",
    response_model=list[HazirlamaIstasyonuGirdisi],
    dependencies=[_okuma_yetkisi],
)
async def istasyonlari_listele(
    pasifleri_goster: bool = False,
    service: YonetimService = Depends(get_yonetim_service),
) -> list[PreparationStation]:
    return await service.istasyonlari_listele(pasifleri_goster)


@router.post(
    "/hazirlama-istasyonlari",
    response_model=HazirlamaIstasyonuGirdisi,
    status_code=status.HTTP_201_CREATED,
    dependencies=[_yazma_yetkisi],
)
async def istasyon_olustur(
    istek: HazirlamaIstasyonuOlusturIste,
    service: YonetimService = Depends(get_yonetim_service),
) -> PreparationStation:
    return await service.istasyon_olustur(
        istek.kod,
        istek.ad,
        istek.aktif_mi,
    )


@router.patch(
    "/hazirlama-istasyonlari/{istasyon_id}",
    response_model=HazirlamaIstasyonuGirdisi,
    dependencies=[_yazma_yetkisi],
)
async def istasyon_guncelle(
    istasyon_id: UUID,
    istek: HazirlamaIstasyonuGuncelleIste,
    service: YonetimService = Depends(get_yonetim_service),
) -> PreparationStation:
    return await service.istasyon_guncelle(
        istasyon_id,
        istek.model_dump(exclude_unset=True),
    )


@router.get(
    "/masalar",
    response_model=list[MasaGirdisi],
    dependencies=[_okuma_yetkisi],
)
async def masalari_listele(
    pasifleri_goster: bool = False,
    service: YonetimService = Depends(get_yonetim_service),
) -> list[Table]:
    return await service.masalari_listele(pasifleri_goster)


@router.get(
    "/masalar/qr-linkleri",
    response_model=list[MasaQrBaglantisiCevap],
    dependencies=[_yazma_yetkisi],
)
async def masa_qr_baglantilarini_listele(
    service: YonetimService = Depends(get_yonetim_service),
) -> list[dict[str, object]]:
    return [
        {"masa_id": masa.id, "qr_token": masa.qr_token}
        for masa in await service.masalari_listele(pasifleri_goster=True)
    ]


@router.post(
    "/masalar",
    response_model=MasaGirdisi,
    status_code=status.HTTP_201_CREATED,
    dependencies=[_yazma_yetkisi],
)
async def masa_olustur(
    istek: MasaOlusturIste,
    service: YonetimService = Depends(get_yonetim_service),
) -> Table:
    return await service.masa_olustur(istek.model_dump())


@router.patch(
    "/masalar/{masa_id}",
    response_model=MasaGirdisi,
    dependencies=[_yazma_yetkisi],
)
async def masa_guncelle(
    masa_id: UUID,
    istek: MasaGuncelleIste,
    service: YonetimService = Depends(get_yonetim_service),
) -> Table:
    return await service.masa_guncelle(
        masa_id,
        istek.model_dump(exclude_unset=True),
    )


@router.delete(
    "/masalar/{masa_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[_yazma_yetkisi],
)
async def masa_arsivle(
    masa_id: UUID,
    service: YonetimService = Depends(get_yonetim_service),
) -> Response:
    await service.masa_arsivle(masa_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/roller",
    response_model=list[RolYonetimGirdisi],
    dependencies=[_okuma_yetkisi],
)
async def rolleri_listele(
    service: YonetimService = Depends(get_yonetim_service),
) -> list[Rol]:
    return await service.rolleri_listele()


@router.patch(
    "/roller/{rol_kodu}/durum",
    response_model=RolYonetimGirdisi,
    dependencies=[_yazma_yetkisi],
)
async def rol_durumunu_guncelle(
    rol_kodu: str,
    istek: VarlikDurumuGuncelleIste,
    service: YonetimService = Depends(get_yonetim_service),
) -> Rol:
    return await service.rol_durumunu_guncelle(
        rol_kodu.upper(),
        istek.aktif_mi,
    )


@router.patch(
    "/kullanicilar/{kullanici_id}/durum",
    response_model=KullaniciCevap,
    dependencies=[_yazma_yetkisi],
)
async def kullanici_durumunu_guncelle(
    kullanici_id: UUID,
    istek: VarlikDurumuGuncelleIste,
    service: YonetimService = Depends(get_yonetim_service),
) -> Kullanici:
    return await service.kullanici_durumunu_guncelle(
        kullanici_id,
        istek.aktif_mi,
    )


@router.get(
    "/masa-acilma-istekleri",
    response_model=list[MasaAcmaIstekYonetimCevap],
)
async def bekleyen_masa_acilma_isteklerini_listele(
    _: Kullanici = Depends(
        gerektir_roller("GARSON", "KASA", "MUDUR", "YONETICI")
    ),
    service: MusteriService = Depends(get_musteri_service),
) -> list[dict[str, object]]:
    istekler = await service.bekleyen_masa_acma_isteklerini_listele()
    return [
        {
            "id": istek.id,
            "masa_id": istek.masa_id,
            "masa_numarasi": istek.masa.numara,
            "masa_adi": istek.masa.ad,
            "bolge": istek.masa.bolge,
            "durum": istek.durum,
            "olusturma_tarihi": istek.olusturma_tarihi,
        }
        for istek in istekler
    ]


@router.post(
    "/masa-acilma-istekleri/{istek_id}/karar",
    response_model=MasaAcmaIstekYonetimCevap,
)
async def masa_acilma_istegine_karar_ver(
    istek_id: UUID,
    karar: MasaAcmaKarariIste,
    kullanici: Kullanici = Depends(
        gerektir_roller("GARSON", "KASA", "MUDUR", "YONETICI")
    ),
    service: MusteriService = Depends(get_musteri_service),
) -> dict[str, object]:
    istek = await service.masa_acma_istegine_karar_ver(
        istek_id,
        karar.karar,
        kullanici.id,
    )
    masa = istek.masa
    return {
        "id": istek.id,
        "masa_id": istek.masa_id,
        "masa_numarasi": masa.numara,
        "masa_adi": masa.ad,
        "bolge": masa.bolge,
        "durum": istek.durum,
        "olusturma_tarihi": istek.olusturma_tarihi,
    }
