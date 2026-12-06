from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import gerektir_roller
from app.core.exceptions import AppException
from app.db.session import get_db_session
from app.models import Kullanici
from app.schemas.istasyon import (
    IstasyonKalemDurumuCevap,
    IstasyonKalemDurumuGuncelleIste,
)
from app.services.istasyon import IstasyonService


router = APIRouter(prefix="/istasyon", tags=["Hazırlama istasyonu"])


@router.get(
    "/siparisler",
    dependencies=[Depends(gerektir_roller("BAR", "MUTFAK"))],
)
async def istasyon_siparislerini_listele(
    request: Request,
    kullanici: Kullanici = Depends(gerektir_roller("BAR", "MUTFAK")),
    session: AsyncSession = Depends(get_db_session),
) -> list[dict[str, object]]:
    aktif_rol = getattr(request.state, "aktif_rol", None)
    if aktif_rol not in {"BAR", "MUTFAK"}:
        roller = {rol.kod for rol in kullanici.roller if rol.aktif_mi}
        istasyon_rolleri = roller.intersection({"BAR", "MUTFAK"})
        if len(istasyon_rolleri) != 1:
            raise AppException("İstasyon kuyruğu için aktif rol seçilmelidir.", 400)
        aktif_rol = next(iter(istasyon_rolleri))
    return await IstasyonService(session).siparisleri_listele(aktif_rol)


@router.patch(
    "/siparis-kalemleri/{kalem_id}/durum",
    response_model=IstasyonKalemDurumuCevap,
)
async def istasyon_kalem_durumunu_guncelle(
    kalem_id: UUID,
    istek: IstasyonKalemDurumuGuncelleIste,
    request: Request,
    kullanici: Kullanici = Depends(gerektir_roller("BAR", "MUTFAK")),
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, object]:
    aktif_rol = getattr(request.state, "aktif_rol", None)
    if aktif_rol not in {"BAR", "MUTFAK"}:
        roller = {rol.kod for rol in kullanici.roller if rol.aktif_mi}
        istasyon_rolleri = roller.intersection({"BAR", "MUTFAK"})
        if len(istasyon_rolleri) != 1:
            raise AppException("İstasyon kuyruğu için aktif rol seçilmelidir.", 400)
        aktif_rol = next(iter(istasyon_rolleri))
    return await IstasyonService(session).kalem_durumunu_guncelle(
        aktif_rol,
        kalem_id,
        istek.durum,
        kullanici.id,
    )
