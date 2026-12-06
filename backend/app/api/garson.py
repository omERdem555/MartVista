from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_garson_service, gerektir_roller
from app.models import Kullanici
from app.schemas.garson import (
    GarsonMasaCevap,
    GarsonMasaDetayCevap,
    GarsonSiparisCevap,
    GarsonSiparisYazIste,
    SiparisDegisiklikIstegiCevap,
    SiparisDegisiklikIstegiKarariIste,
)
from app.schemas.operasyon import SiparisDurumuGuncelleIste
from app.services.garson import GarsonService


router = APIRouter(
    prefix="/garson",
    tags=["Garson"],
    dependencies=[Depends(gerektir_roller("GARSON"))],
)


@router.get("/masalar", response_model=list[GarsonMasaCevap])
async def masalari_listele(
    service: GarsonService = Depends(get_garson_service),
) -> list[dict[str, object]]:
    return await service.masalari_listele()


@router.get(
    "/oturumlar/{masa_oturumu_id}",
    response_model=GarsonMasaDetayCevap,
)
async def masa_detayini_getir(
    masa_oturumu_id: UUID,
    service: GarsonService = Depends(get_garson_service),
) -> dict[str, object]:
    return await service.masa_detayini_getir(masa_oturumu_id)


@router.post(
    "/oturumlar/{masa_oturumu_id}/siparisler",
    response_model=GarsonSiparisCevap,
    status_code=status.HTTP_201_CREATED,
)
async def manuel_siparis_olustur(
    masa_oturumu_id: UUID,
    istek: GarsonSiparisYazIste,
    service: GarsonService = Depends(get_garson_service),
) -> dict[str, object]:
    return await service.manuel_siparis_olustur(
        masa_oturumu_id,
        istek.kalemler,
    )


@router.put(
    "/siparisler/{siparis_id}",
    response_model=GarsonSiparisCevap,
)
async def siparisi_duzenle(
    siparis_id: UUID,
    istek: GarsonSiparisYazIste,
    service: GarsonService = Depends(get_garson_service),
) -> dict[str, object]:
    return await service.siparisi_duzenle(siparis_id, istek.kalemler)


@router.delete(
    "/siparisler/{siparis_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def siparisi_iptal_et(
    siparis_id: UUID,
    service: GarsonService = Depends(get_garson_service),
) -> None:
    await service.siparisi_iptal_et(siparis_id)


@router.post(
    "/siparisler/{siparis_id}/teslim-et",
    response_model=GarsonSiparisCevap,
)
async def hazir_siparisi_teslim_et(
    siparis_id: UUID,
    service: GarsonService = Depends(get_garson_service),
) -> dict[str, object]:
    return await service.hazir_siparisi_teslim_et(siparis_id)


@router.patch(
    "/siparisler/{siparis_id}/durum",
    response_model=GarsonSiparisCevap,
)
async def siparis_durumunu_guncelle(
    siparis_id: UUID,
    istek: SiparisDurumuGuncelleIste,
    service: GarsonService = Depends(get_garson_service),
) -> dict[str, object]:
    return await service.siparis_durumunu_guncelle(
        siparis_id,
        istek.durum,
    )


@router.get(
    "/degisiklik-istekleri",
    response_model=list[SiparisDegisiklikIstegiCevap],
)
async def degisiklik_isteklerini_listele(
    service: GarsonService = Depends(get_garson_service),
) -> list[dict[str, object]]:
    return await service.degisiklik_isteklerini_listele()


@router.post(
    "/degisiklik-istekleri/{istek_id}/karar",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def degisiklik_istegine_karar_ver(
    istek_id: UUID,
    istek: SiparisDegisiklikIstegiKarariIste,
    kullanici: Kullanici = Depends(gerektir_roller("GARSON")),
    service: GarsonService = Depends(get_garson_service),
) -> None:
    await service.degisiklik_istegine_karar_ver(
        istek_id,
        kullanici.id,
        istek.karar,
    )
