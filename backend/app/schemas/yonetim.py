from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class KategoriGirdisi(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ad: str
    sira: int
    aktif_mi: bool


class KategoriOlusturIste(BaseModel):
    ad: str = Field(min_length=1, max_length=100)
    sira: int = Field(default=0, ge=0)
    aktif_mi: bool = True

    @field_validator("ad", mode="before")
    @classmethod
    def adi_temizle(cls, deger: object) -> object:
        return deger.strip() if isinstance(deger, str) else deger


class KategoriGuncelleIste(BaseModel):
    ad: Optional[str] = Field(default=None, min_length=1, max_length=100)
    sira: Optional[int] = Field(default=None, ge=0)
    aktif_mi: Optional[bool] = None

    @field_validator("ad", mode="before")
    @classmethod
    def adi_temizle(cls, deger: object) -> object:
        return deger.strip() if isinstance(deger, str) else deger


class UrunGirdisi(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kategori_id: UUID
    hazirlama_istasyonu_id: UUID
    ad: str
    aciklama: Optional[str]
    gorsel_yolu: Optional[str]
    fiyat: Decimal
    aktif_mi: bool


class UrunOlusturIste(BaseModel):
    kategori_id: UUID
    hazirlama_istasyonu_id: UUID
    ad: str = Field(min_length=1, max_length=150)
    aciklama: Optional[str] = None
    fiyat: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    aktif_mi: bool = True

    @field_validator("ad", mode="before")
    @classmethod
    def adi_temizle(cls, deger: object) -> object:
        return deger.strip() if isinstance(deger, str) else deger


class UrunGuncelleIste(BaseModel):
    kategori_id: Optional[UUID] = None
    hazirlama_istasyonu_id: Optional[UUID] = None
    ad: Optional[str] = Field(default=None, min_length=1, max_length=150)
    aciklama: Optional[str] = None
    fiyat: Optional[Decimal] = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )
    aktif_mi: Optional[bool] = None

    @field_validator("ad", mode="before")
    @classmethod
    def adi_temizle(cls, deger: object) -> object:
        return deger.strip() if isinstance(deger, str) else deger


class UrunSecenegiGirdisi(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    urun_id: UUID
    ad: str
    ek_fiyat: Decimal
    aktif_mi: bool


class UrunSecenegiOlusturIste(BaseModel):
    urun_id: UUID
    ad: str = Field(min_length=1, max_length=150)
    ek_fiyat: Decimal = Field(default=Decimal("0"), ge=0, max_digits=10, decimal_places=2)
    aktif_mi: bool = True

    @field_validator("ad", mode="before")
    @classmethod
    def adi_temizle(cls, deger: object) -> object:
        return deger.strip() if isinstance(deger, str) else deger


class UrunSecenegiGuncelleIste(BaseModel):
    ad: Optional[str] = Field(default=None, min_length=1, max_length=150)
    ek_fiyat: Optional[Decimal] = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )
    aktif_mi: Optional[bool] = None

    @field_validator("ad", mode="before")
    @classmethod
    def adi_temizle(cls, deger: object) -> object:
        return deger.strip() if isinstance(deger, str) else deger


class HazirlamaIstasyonuGirdisi(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kod: str
    ad: str
    aktif_mi: bool


class HazirlamaIstasyonuOlusturIste(BaseModel):
    kod: str
    ad: str = Field(min_length=1, max_length=100)
    aktif_mi: bool = True

    @field_validator("kod", mode="before")
    @classmethod
    def kodu_buyut(cls, deger: object) -> object:
        return deger.strip().upper() if isinstance(deger, str) else deger

    @field_validator("ad", mode="before")
    @classmethod
    def adi_temizle(cls, deger: object) -> object:
        return deger.strip() if isinstance(deger, str) else deger


class HazirlamaIstasyonuGuncelleIste(BaseModel):
    ad: Optional[str] = Field(default=None, min_length=1, max_length=100)
    aktif_mi: Optional[bool] = None

    @field_validator("ad", mode="before")
    @classmethod
    def adi_temizle(cls, deger: object) -> object:
        return deger.strip() if isinstance(deger, str) else deger


class MasaGirdisi(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    numara: int
    ad: str
    bolge: Optional[str]
    kapasite: int
    aktif_mi: bool


class MasaQrBaglantisiCevap(BaseModel):
    masa_id: UUID
    qr_token: str


class MasaOlusturIste(BaseModel):
    numara: int = Field(gt=0)
    ad: str = Field(min_length=1, max_length=50)
    bolge: Optional[str] = Field(default=None, max_length=100)
    kapasite: int = Field(gt=0, le=32767)

    @field_validator("ad", mode="before")
    @classmethod
    def adi_temizle(cls, deger: object) -> object:
        return deger.strip() if isinstance(deger, str) else deger

    @field_validator("bolge", mode="before")
    @classmethod
    def bolgeyi_temizle(cls, deger: object) -> object:
        if isinstance(deger, str):
            return deger.strip() or None
        return deger


class MasaGuncelleIste(BaseModel):
    numara: Optional[int] = Field(default=None, gt=0)
    ad: Optional[str] = Field(default=None, min_length=1, max_length=50)
    bolge: Optional[str] = Field(default=None, max_length=100)
    kapasite: Optional[int] = Field(default=None, gt=0, le=32767)
    aktif_mi: Optional[bool] = None

    @field_validator("ad", mode="before")
    @classmethod
    def adi_temizle(cls, deger: object) -> object:
        return deger.strip() if isinstance(deger, str) else deger

    @field_validator("bolge", mode="before")
    @classmethod
    def bolgeyi_temizle(cls, deger: object) -> object:
        if isinstance(deger, str):
            return deger.strip() or None
        return deger


class RolYonetimGirdisi(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kod: str
    ad: str
    aktif_mi: bool


class SistemEtkinligiCevap(BaseModel):
    id: UUID
    kullanici_adi: Optional[str]
    ad_soyad: Optional[str]
    rol_kodu: Optional[str]
    istasyon: str
    yontem: str
    yol: str
    sonuc_kodu: int
    sonuc: str
    olusturma_tarihi: datetime

    model_config = ConfigDict(from_attributes=True)


class VarlikDurumuGuncelleIste(BaseModel):
    aktif_mi: bool
