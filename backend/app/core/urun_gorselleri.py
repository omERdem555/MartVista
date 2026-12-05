import asyncio
from io import BytesIO
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

from app.core.config import get_settings
from app.core.exceptions import AppException


_MAKSIMUM_DOSYA_BOYUTU = 5 * 1024 * 1024
_MAKSIMUM_GORSEL_PIKSELI = 20_000_000
_IZINLI_GORSELLER = {
    "image/jpeg": (".jpg", "JPEG", lambda veri: veri.startswith(b"\xff\xd8\xff")),
    "image/png": (
        ".png",
        "PNG",
        lambda veri: veri.startswith(b"\x89PNG\r\n\x1a\n"),
    ),
    "image/webp": (
        ".webp",
        "WEBP",
        lambda veri: (
            len(veri) >= 12
            and veri.startswith(b"RIFF")
            and veri[8:12] == b"WEBP"
        ),
    ),
}


def urun_gorsel_dizini() -> Path:
    dizin = get_settings().product_image_directory
    if not dizin.is_absolute():
        dizin = Path(__file__).resolve().parents[2] / dizin
    return dizin.resolve()


class UrunGorselDeposu:
    def __init__(self, dizin: Optional[Path] = None) -> None:
        self.dizin = (dizin or urun_gorsel_dizini()).resolve()

    async def kaydet(self, dosya: UploadFile) -> tuple[str, str]:
        gorsel_turu = _IZINLI_GORSELLER.get(dosya.content_type or "")
        if gorsel_turu is None:
            raise AppException(
                "Yalnızca PNG, JPEG veya WebP görsel yüklenebilir.",
                415,
            )

        veri = await dosya.read(_MAKSIMUM_DOSYA_BOYUTU + 1)
        if not veri:
            raise AppException("Görsel dosyası boş olamaz.", 422)
        if len(veri) > _MAKSIMUM_DOSYA_BOYUTU:
            raise AppException(
                "Görsel dosyası en fazla 5 MB olabilir.",
                413,
            )
        uzanti, beklenen_bicim, imza_dogrula = gorsel_turu
        if not imza_dogrula(veri):
            raise AppException(
                "Dosya içeriği seçilen görsel türüyle eşleşmiyor.",
                415,
            )
        try:
            with Image.open(BytesIO(veri)) as resim:
                if resim.format != beklenen_bicim:
                    raise AppException(
                        "Görsel biçimi seçilen dosya türüyle eşleşmiyor.",
                        415,
                    )
                if resim.width * resim.height > _MAKSIMUM_GORSEL_PIKSELI:
                    raise AppException(
                        "Görsel çözünürlüğü izin verilen sınırı aşıyor.",
                        413,
                    )
                resim.load()
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
            raise AppException("Geçerli bir görsel dosyası yükleyin.", 415) from None

        dosya_adi = f"{uuid4().hex}{uzanti}"
        hedef = self.dizin / dosya_adi
        await asyncio.to_thread(self._dosyayi_yaz, hedef, veri)
        return dosya_adi, f"/api/medya/urunler/{dosya_adi}"

    async def sil(self, dosya_adi: Optional[str]) -> None:
        if not dosya_adi or Path(dosya_adi).name != dosya_adi:
            return
        hedef = self.dizin / dosya_adi
        await asyncio.to_thread(self._dosyayi_sil, hedef)

    @staticmethod
    def _dosyayi_yaz(hedef: Path, veri: bytes) -> None:
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(veri)

    @staticmethod
    def _dosyayi_sil(hedef: Path) -> None:
        try:
            hedef.unlink()
        except FileNotFoundError:
            return
