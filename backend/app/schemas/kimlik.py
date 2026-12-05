from typing import Any, List
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GirisIste(BaseModel):
    kullanici_adi: str = Field(min_length=1, max_length=100)
    parola: str = Field(min_length=1, max_length=128)


class ErisimTokeniCevap(BaseModel):
    erisim_tokeni: str
    token_turu: str = "bearer"
    gecerlilik_suresi_saniye: int


class RolCevap(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kod: str
    ad: str
    aktif_mi: bool


class KullaniciCevap(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kullanici_adi: str
    ad_soyad: str
    aktif_mi: bool
    onay_bekliyor: bool
    roller: List[RolCevap]


class KayitIste(BaseModel):
    kullanici_adi: str = Field(min_length=3, max_length=100)
    ad_soyad: str = Field(min_length=1, max_length=150)
    parola: str = Field(min_length=12, max_length=128)
    rol_kodlari: List[str] = Field(min_length=1, max_length=5)

    @field_validator("kullanici_adi", mode="before")
    @classmethod
    def kullanici_adini_normalize_et(cls, deger: Any) -> Any:
        if isinstance(deger, str):
            normalize_deger = deger.strip().lower()
            if not normalize_deger:
                raise ValueError("Kullanıcı adı boş olamaz.")
            return normalize_deger
        return deger

    @field_validator("ad_soyad", mode="before")
    @classmethod
    def ad_soyadi_temizle(cls, deger: Any) -> Any:
        if isinstance(deger, str):
            normalize_deger = deger.strip()
            if not normalize_deger:
                raise ValueError("Ad soyad boş olamaz.")
            return normalize_deger
        return deger

    @field_validator("rol_kodlari")
    @classmethod
    def istenen_rolleri_dogrula(cls, roller: List[str]) -> List[str]:
        izinli_roller = {"GARSON", "BAR", "MUTFAK", "KASA", "MUDUR"}
        normalize_roller = [rol.strip().upper() for rol in roller]
        if len(set(normalize_roller)) != len(normalize_roller):
            raise ValueError("Aynı rol birden fazla kez seçilemez.")
        if not set(normalize_roller).issubset(izinli_roller):
            raise ValueError("İstenen roller kayıt için uygun değil.")
        return normalize_roller


class KayitBasvuruCevap(BaseModel):
    mesaj: str


class KullaniciOlusturIste(BaseModel):
    kullanici_adi: str = Field(min_length=3, max_length=100)
    ad_soyad: str = Field(min_length=1, max_length=150)
    parola: str = Field(min_length=12, max_length=128)
    rol_kodlari: List[str] = Field(min_length=1)

    @field_validator("kullanici_adi", mode="before")
    @classmethod
    def kullanici_adini_normalize_et(cls, deger: Any) -> Any:
        if isinstance(deger, str):
            return deger.strip().lower()
        return deger


    @field_validator("ad_soyad", mode="before")
    @classmethod
    def ad_soyadi_temizle(cls, deger: Any) -> Any:
        if isinstance(deger, str):
            return deger.strip()
        return deger


class KullaniciRolleriniDegistirIste(BaseModel):
    rol_kodlari: List[str] = Field(min_length=1)


class KullaniciParolasiniDegistirIste(BaseModel):
    parola: str = Field(min_length=12, max_length=128)
