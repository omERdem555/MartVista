from decimal import Decimal
from types import SimpleNamespace

from app.services.operasyon import OperasyonService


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
