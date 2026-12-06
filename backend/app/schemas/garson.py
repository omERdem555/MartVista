from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class GarsonSiparisKalemiYazIste(BaseModel):
    urun_id: UUID
    adet: int = Field(gt=0, le=99)
    musteri_notu: Optional[str] = Field(default=None, max_length=1000)
    urun_secenegi_idleri: list[UUID] = Field(default_factory=list, max_length=20)


class GarsonSiparisYazIste(BaseModel):
    kalemler: list[GarsonSiparisKalemiYazIste] = Field(min_length=1, max_length=50)


class GarsonSiparisKalemiCevap(BaseModel):
    id: UUID
    urun_id: UUID
    urun_adi: str
    birim_fiyat: Decimal
    adet: int
    musteri_notu: Optional[str]
    degisiklikler: list[dict[str, object]] = Field(default_factory=list)
    durum: str
    secenekler: list[dict[str, object]]


class GarsonSiparisCevap(BaseModel):
    id: UUID
    masa_oturumu_id: UUID
    masa_numarasi: int
    masa_adi: str
    kaynak: str
    durum: str
    olusturma_tarihi: datetime
    toplam: Decimal
    kalemler: list[GarsonSiparisKalemiCevap]


class GarsonMasaCevap(BaseModel):
    masa_oturumu_id: UUID
    masa_id: UUID
    masa_numarasi: int
    masa_adi: str
    bolge: Optional[str]
    acilis_tarihi: datetime
    siparis_sayisi: int
    hazir_siparis_sayisi: int


class GarsonMasaDetayCevap(GarsonMasaCevap):
    siparisler: list[GarsonSiparisCevap]


class SiparisDegisiklikIstegiYazIste(BaseModel):
    siparis_kalemi_id: Optional[UUID] = None
    aciklama: str = Field(min_length=3, max_length=1000)


class SiparisDegisiklikIstegiKarariIste(BaseModel):
    karar: Literal["KABUL_ET", "REDDET"]


class SiparisDegisiklikIstegiCevap(BaseModel):
    id: UUID
    siparis_id: UUID
    masa_oturumu_id: UUID
    masa_numarasi: int
    masa_adi: str
    aciklama: str
    urun_adi: str
    durum: str
    olusturma_tarihi: datetime


class MusteriSiparisDegisiklikIstegiCevap(BaseModel):
    id: UUID
    siparis_id: UUID
    aciklama: str
    durum: str
    olusturma_tarihi: datetime
