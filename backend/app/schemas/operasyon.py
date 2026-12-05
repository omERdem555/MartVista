from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.kimlik import RolCevap


class SiparisKalemiOperasyonCevap(BaseModel):
    id: UUID
    urun_adi: str
    birim_fiyat: Decimal
    adet: int
    musteri_notu: Optional[str]
    durum: str
    secenekler: list[dict[str, object]]


class SiparisOperasyonCevap(BaseModel):
    id: UUID
    masa_numarasi: int
    masa_adi: str
    durum: str
    olusturma_tarihi: datetime
    toplam: Decimal
    kalemler: list[SiparisKalemiOperasyonCevap]


class SiparisDurumuGuncelleIste(BaseModel):
    durum: Literal["HAZIRLANIYOR", "HAZIR", "TESLIM_EDILDI"]


class AcikMasaCevap(BaseModel):
    masa_oturumu_id: UUID
    masa_id: UUID
    masa_numarasi: int
    masa_adi: str
    acilis_tarihi: datetime
    siparis_toplami: Decimal
    tahsil_edilen: Decimal
    kalan_tutar: Decimal


class GelirDonemiCevap(BaseModel):
    donem: str
    toplam: Decimal


class PersonelOperasyonCevap(BaseModel):
    id: UUID
    kullanici_adi: str
    ad_soyad: str
    roller: list[RolCevap]

    model_config = ConfigDict(from_attributes=True)


class HesapIstegiCevap(BaseModel):
    id: UUID
    masa_oturumu_id: UUID
    masa_numarasi: int
    masa_adi: str
    talep_tarihi: datetime
    durum: str


class TahsilatIste(BaseModel):
    tutar: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    yontem: Literal["NAKIT", "KART", "DIGER"]
    hesap_istegi_id: Optional[UUID] = None


class TahsilatCevap(BaseModel):
    id: UUID
    masa_oturumu_id: UUID
    yontem: str
    tutar: Decimal
    durum: str
    kalan_tutar: Decimal
    masa_kapandi: bool

    model_config = ConfigDict(from_attributes=True)
