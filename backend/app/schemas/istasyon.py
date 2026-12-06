from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class IstasyonKalemDurumuGuncelleIste(BaseModel):
    durum: Literal["HAZIRLANIYOR", "HAZIR"]


class IstasyonKalemDurumuCevap(BaseModel):
    id: UUID
    durum: str
    siparis_durumu: str
