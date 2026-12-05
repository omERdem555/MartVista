from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.dependencies import (
    get_operasyon_service,
    gerektir_roller,
)
from app.models import Kullanici
from app.schemas.operasyon import (
    AcikMasaCevap,
    GelirDonemiCevap,
    HesapIstegiCevap,
    PersonelOperasyonCevap,
    SiparisDurumuGuncelleIste,
    SiparisOperasyonCevap,
    TahsilatCevap,
    TahsilatIste,
)
from app.services.operasyon import OperasyonService


operasyon_router = APIRouter(prefix="/operasyon", tags=["Operasyon"])
kasa_router = APIRouter(prefix="/kasa", tags=["Kasa"])
_mudur_yetkisi = gerektir_roller("MUDUR")
_kasa_yetkisi = gerektir_roller("KASA")


@operasyon_router.get(
    "/siparisler",
    response_model=list[SiparisOperasyonCevap],
    dependencies=[Depends(_mudur_yetkisi)],
)
async def siparisleri_listele(
    service: OperasyonService = Depends(get_operasyon_service),
) -> list[dict[str, object]]:
    return await service.siparisleri_listele()


@operasyon_router.patch(
    "/siparisler/{siparis_id}/durum",
    response_model=SiparisOperasyonCevap,
    dependencies=[Depends(_mudur_yetkisi)],
)
async def siparis_durumunu_guncelle(
    siparis_id: UUID,
    istek: SiparisDurumuGuncelleIste,
    service: OperasyonService = Depends(get_operasyon_service),
) -> dict[str, object]:
    return await service.siparis_durumunu_guncelle(
        siparis_id,
        istek.durum,
    )


@operasyon_router.get(
    "/masalar",
    response_model=list[AcikMasaCevap],
    dependencies=[Depends(_mudur_yetkisi)],
)
async def acik_masalari_listele(
    service: OperasyonService = Depends(get_operasyon_service),
) -> list[dict[str, object]]:
    return await service.acik_masalari_listele()


@kasa_router.get(
    "/masalar",
    response_model=list[AcikMasaCevap],
    dependencies=[Depends(_kasa_yetkisi)],
)
async def kasa_acik_masalari_listele(
    service: OperasyonService = Depends(get_operasyon_service),
) -> list[dict[str, object]]:
    return await service.acik_masalari_listele()


@operasyon_router.get(
    "/gelir",
    response_model=list[GelirDonemiCevap],
    dependencies=[Depends(_mudur_yetkisi)],
)
async def gelir_raporunu_getir(
    donem: Literal["gunluk", "aylik"] = "gunluk",
    service: OperasyonService = Depends(get_operasyon_service),
) -> list[dict[str, object]]:
    return await service.gelir_raporu(donem)


@operasyon_router.get(
    "/personel",
    response_model=list[PersonelOperasyonCevap],
    dependencies=[Depends(_mudur_yetkisi)],
)
async def operasyon_personelini_listele(
    service: OperasyonService = Depends(get_operasyon_service),
) -> list[Kullanici]:
    return await service.personeli_listele()


@kasa_router.get(
    "/hesap-istekleri",
    response_model=list[HesapIstegiCevap],
    dependencies=[Depends(_kasa_yetkisi)],
)
async def hesap_isteklerini_listele(
    service: OperasyonService = Depends(get_operasyon_service),
) -> list[dict[str, object]]:
    return await service.hesap_isteklerini_listele()


@kasa_router.post(
    "/oturumlar/{masa_oturumu_id}/tahsilatlar",
    response_model=TahsilatCevap,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_kasa_yetkisi)],
)
async def tahsilat_yap(
    masa_oturumu_id: UUID,
    istek: TahsilatIste,
    kullanici: Kullanici = Depends(_kasa_yetkisi),
    service: OperasyonService = Depends(get_operasyon_service),
) -> dict[str, object]:
    return await service.tahsilat_yap(
        masa_oturumu_id,
        kullanici.id,
        istek.tutar,
        istek.yontem,
        istek.hesap_istegi_id,
    )
