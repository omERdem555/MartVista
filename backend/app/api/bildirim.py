from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.dependencies import gerektir_roller
from app.db.session import get_db_session
from app.models import Bildirim, Kullanici


router = APIRouter(prefix="/bildirimler", tags=["Bildirimler"])
personel = Depends(
    gerektir_roller("GARSON", "BAR", "MUTFAK", "KASA", "MUDUR", "YONETICI")
)


@router.get("")
async def bildirimleri_listele(
    request: Request,
    limit: int = Query(default=50, ge=1, le=100),
    kullanici: Kullanici = personel,
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, object]:
    aktif_rol = _aktif_rol_kodu(request, kullanici)
    if aktif_rol == "YONETICI":
        return {"bildirimler": [], "okunmamis_sayisi": 0}
    filtreler = [
        Bildirim.alici_kullanici_id == kullanici.id,
        Bildirim.okundu_mu.is_(False),
    ]
    if aktif_rol is not None:
        filtreler.append(Bildirim.alici_rol_kodu == aktif_rol)
    sonuc = await session.scalars(
        select(Bildirim)
        .options(selectinload(Bildirim.uretici_kullanici))
        .where(*filtreler)
        .order_by(Bildirim.olusturma_tarihi.desc())
        .limit(limit)
    )
    okunmamis = await session.scalar(
        select(func.count(Bildirim.id)).where(*filtreler)
    )
    return {
        "bildirimler": [_bildirimi_aktar(bildirim) for bildirim in sonuc],
        "okunmamis_sayisi": int(okunmamis or 0),
    }


@router.post("/okunmamis/okundu")
async def tumunu_okundu_isaretle(
    request: Request,
    kullanici: Kullanici = personel,
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, int]:
    aktif_rol = _aktif_rol_kodu(request, kullanici)
    if aktif_rol == "YONETICI":
        return {"guncellenen": 0}
    filtreler = [
        Bildirim.alici_kullanici_id == kullanici.id,
        Bildirim.okundu_mu.is_(False),
    ]
    if aktif_rol is not None:
        filtreler.append(Bildirim.alici_rol_kodu == aktif_rol)
    sonuc = await session.execute(
        update(Bildirim)
        .where(*filtreler)
        .values(okundu_mu=True, okundu_tarihi=datetime.now(timezone.utc))
    )
    return {"guncellenen": int(sonuc.rowcount or 0)}


@router.post("/{bildirim_id}/okundu")
async def okundu_isaretle(
    bildirim_id: UUID,
    request: Request,
    kullanici: Kullanici = personel,
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, bool]:
    filtreler = [
        Bildirim.id == bildirim_id,
        Bildirim.alici_kullanici_id == kullanici.id,
    ]
    aktif_rol = _aktif_rol_kodu(request, kullanici)
    if aktif_rol is not None:
        filtreler.append(Bildirim.alici_rol_kodu == aktif_rol)
    bildirim = await session.scalar(
        select(Bildirim).where(*filtreler)
    )
    if bildirim is None:
        raise HTTPException(status_code=404, detail="Bildirim bulunamadı.")
    if not bildirim.okundu_mu:
        bildirim.okundu_mu = True
        bildirim.okundu_tarihi = datetime.now(timezone.utc)
    return {"okundu_mu": True}


def _bildirimi_aktar(bildirim: Bildirim) -> dict[str, object]:
    return {
        "id": str(bildirim.id),
        "olay_id": str(bildirim.olay_id),
        "alici_rol_kodu": bildirim.alici_rol_kodu,
        "olay_turu": bildirim.olay_turu,
        "baslik": bildirim.baslik,
        "mesaj": bildirim.mesaj,
        "uretici": (
            bildirim.uretici_kullanici.ad_soyad
            if bildirim.uretici_kullanici
            else _uretici_etiketi(bildirim.uretici_turu)
        ),
        "uretici_turu": bildirim.uretici_turu,
        "kaynak_varlik_turu": bildirim.kaynak_varlik_turu,
        "kaynak_varlik_id": (
            str(bildirim.kaynak_varlik_id)
            if bildirim.kaynak_varlik_id
            else None
        ),
        "icerik": bildirim.icerik,
        "okundu_mu": bildirim.okundu_mu,
        "okundu_tarihi": (
            bildirim.okundu_tarihi.isoformat()
            if bildirim.okundu_tarihi
            else None
        ),
        "olusturma_tarihi": bildirim.olusturma_tarihi.isoformat(),
    }


def _uretici_etiketi(tur: str) -> str:
    return {"MUSTERI": "Müşteri", "SISTEM": "Sistem"}.get(tur, tur.title())


def _aktif_rol_kodu(request: Request, kullanici: Kullanici) -> Optional[str]:
    secili_rol = getattr(request.state, "aktif_rol", None)
    if secili_rol:
        return secili_rol
    roller = [rol.kod for rol in kullanici.roller if rol.aktif_mi]
    return roller[0] if len(roller) == 1 else None
