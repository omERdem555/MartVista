from enum import Enum


class SepetDurumu(str, Enum):
    AKTIF = "AKTIF"
    GONDERILDI = "GONDERILDI"
    TERKEDILDI = "TERKEDILDI"
    ACTIVE = "AKTIF"
    SUBMITTED = "GONDERILDI"
    ABANDONED = "TERKEDILDI"


class SiparisKaynaği(str, Enum):
    QR = "QR"
    GARSON = "GARSON"
    WAITER = "GARSON"


class SiparisDurumu(str, Enum):
    YENI = "YENI"
    HAZIRLANIYOR = "HAZIRLANIYOR"
    HAZIR = "HAZIR"
    TESLIM_EDILDI = "TESLIM_EDILDI"
    IPTAL = "IPTAL"
    NEW = "YENI"
    IN_PROGRESS = "HAZIRLANIYOR"
    COMPLETED = "TESLIM_EDILDI"
    CANCELLED = "IPTAL"


class SiparisKalemDurumu(str, Enum):
    YENI = "YENI"
    HAZIRLANIYOR = "HAZIRLANIYOR"
    HAZIR = "HAZIR"
    TESLIM_EDILDI = "TESLIM_EDILDI"
    IPTAL = "IPTAL"
    NEW = "YENI"
    PREPARING = "HAZIRLANIYOR"
    COMPLETED = "TESLIM_EDILDI"
    CANCELLED = "IPTAL"


CartStatus = SepetDurumu
OrderSource = SiparisKaynaği
OrderStatus = SiparisDurumu
OrderItemStatus = SiparisKalemDurumu