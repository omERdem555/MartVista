from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from app.services.operasyon import OperasyonService


async def test_oturum_siparislerini_masa_oturum_idye_gore_gruplar() -> None:
    masa_oturum_id = uuid4()
    siparis = SimpleNamespace(masa_oturum_id=masa_oturum_id)
    sorgu_sonucu = MagicMock()
    sorgu_sonucu.scalars.return_value.all.return_value = [siparis]
    session = AsyncMock()
    session.execute.return_value = sorgu_sonucu

    gruplanmis = await OperasyonService(session)._oturum_siparislerini_getir(
        [masa_oturum_id]
    )

    assert gruplanmis == {masa_oturum_id: [siparis]}


async def test_tahsilatlari_masa_oturum_idye_gore_toplar() -> None:
    masa_oturum_id = uuid4()
    sorgu_sonucu = MagicMock()
    sorgu_sonucu.__iter__.return_value = iter(
        [(masa_oturum_id, Decimal("25.00"))]
    )
    session = AsyncMock()
    session.execute.return_value = sorgu_sonucu

    gruplanmis = await OperasyonService(
        session
    )._tahsilat_toplamlarini_getir([masa_oturum_id])

    assert gruplanmis == {masa_oturum_id: Decimal("25.00")}


def test_siparis_tutari_secenekleri_ve_iptal_edilen_kalemleri_hesaplar() -> None:
    siparis = SimpleNamespace(
        durum="TESLIM_EDILDI",
        kalemler=[
            SimpleNamespace(
                durum="HAZIR",
                birim_fiyat=Decimal("10.00"),
                adet=2,
                secenekler=[
                    SimpleNamespace(ek_fiyat=Decimal("1.50")),
                    SimpleNamespace(ek_fiyat=Decimal("0.50")),
                ],
            ),
            SimpleNamespace(
                durum="IPTAL",
                birim_fiyat=Decimal("99.00"),
                adet=1,
                secenekler=[],
            ),
        ],
    )

    assert OperasyonService._siparis_tutari(siparis) == Decimal("24.00")


def test_iptal_edilen_siparisin_tutari_sifirdir() -> None:
    siparis = SimpleNamespace(
        durum="IPTAL",
        kalemler=[
            SimpleNamespace(
                durum="HAZIR",
                birim_fiyat=Decimal("15.00"),
                adet=1,
                secenekler=[],
            )
        ],
    )

    assert OperasyonService._siparis_tutari(siparis) == Decimal("0")
