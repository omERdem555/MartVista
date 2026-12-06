from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class MusteriKategoriCevap(BaseModel):
    id: UUID
    ad: str
    sira: int


class MusteriUrunSecenegiCevap(BaseModel):
    id: UUID
    ad: str
    ek_fiyat: Decimal


class MusteriUrunCevap(BaseModel):
    id: UUID
    kategori_id: UUID
    ad: str
    aciklama: Optional[str]
    gorsel_yolu: Optional[str]
    fiyat: Decimal
    secenekler: list[MusteriUrunSecenegiCevap]


class MasaAcmaBeklemeCevap(BaseModel):
    durum: Literal["ONAY_BEKLIYOR"] = "ONAY_BEKLIYOR"
    istek_id: UUID
    mesaj: str


class MusteriOturumuCevap(BaseModel):
    durum: Literal["ERISIME_ACIK"] = "ERISIME_ACIK"
    musteri_oturumu_anahtari: str
    masa_id: UUID
    masa_numarasi: int
    masa_adi: str
    sepet_id: UUID


class MasaAcmaIstekDurumuCevap(BaseModel):
    id: UUID
    masa_id: UUID
    durum: Literal["BEKLIYOR", "ONAYLANDI", "REDDEDILDI", "OTURUM_ACILDI"]


class MasaAcmaIstekYonetimCevap(BaseModel):
    id: UUID
    masa_id: UUID
    masa_numarasi: int
    masa_adi: str
    bolge: Optional[str]
    durum: Literal["BEKLIYOR", "ONAYLANDI", "REDDEDILDI", "OTURUM_ACILDI"]
    olusturma_tarihi: datetime


class MasaAcmaKarariIste(BaseModel):
    karar: Literal["ONAYLA", "REDDET"]


class SepetKalemiYazIste(BaseModel):
    urun_id: UUID
    adet: int = Field(gt=0, le=99)
    musteri_notu: Optional[str] = Field(default=None, max_length=1000)
    urun_secenegi_idleri: list[UUID] = Field(default_factory=list, max_length=20)


class SepetKalemiDegistirIste(BaseModel):
    adet: Optional[int] = Field(default=None, gt=0, le=99)
    musteri_notu: Optional[str] = Field(default=None, max_length=1000)
    urun_secenegi_idleri: Optional[list[UUID]] = Field(
        default=None,
        max_length=20,
    )


class SepetKalemSecenegiCevap(BaseModel):
    urun_secenegi_id: UUID
    ad: str
    ek_fiyat: Decimal


class SepetKalemiCevap(BaseModel):
    id: UUID
    urun_id: UUID
    urun_adi: str
    birim_fiyat: Decimal
    adet: int
    musteri_notu: Optional[str]
    secenekler: list[SepetKalemSecenegiCevap]
    satir_toplami: Decimal


class SepetCevap(BaseModel):
    sepet_id: UUID
    kalemler: list[SepetKalemiCevap]
    toplam: Decimal
    durum: Literal["AKTIF", "GONDERILDI", "TERKEDILDI"]


class MusteriOturumBilgisiCevap(BaseModel):
    masa_id: UUID
    masa_numarasi: int
    masa_adi: str
    sepet: SepetCevap
    hesap_istendi: bool
    masa_toplami: Decimal
    tahsil_edilen: Decimal
    kalan_tutar: Decimal


class HesapIstegiCevap(BaseModel):
    id: UUID
    durum: str
    talep_tarihi: datetime
    masa_toplami: Decimal
    tahsil_edilen: Decimal
    kalan_tutar: Decimal


class SiparisKalemiTakipCevap(BaseModel):
    id: UUID
    urun_adi: str
    birim_fiyat: Decimal
    satir_toplami: Decimal
    adet: int
    musteri_notu: Optional[str]
    durum: str
    secenekler: list[SepetKalemSecenegiCevap]
    degisiklikler: list[dict[str, object]]


class MusteriSiparisTakipCevap(BaseModel):
    id: UUID
    kaynak: str
    durum: str
    musteri_degistirebilir_mi: bool
    olusturma_tarihi: datetime
    toplam: Decimal
    kalemler: list[SiparisKalemiTakipCevap]
    degisiklik_istegi_durumu: Optional[str] = None
