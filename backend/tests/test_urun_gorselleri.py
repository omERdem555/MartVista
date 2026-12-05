import base64
from io import BytesIO

import pytest
from fastapi import UploadFile
from starlette.datastructures import Headers

from app.core.exceptions import AppException
from app.core.urun_gorselleri import UrunGorselDeposu


_BIR_PIXEL_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
    "/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
)


def _yukleme(dosya_adi: str, icerik_turu: str, veri: bytes) -> UploadFile:
    return UploadFile(
        filename=dosya_adi,
        file=BytesIO(veri),
        headers=Headers({"content-type": icerik_turu}),
    )


@pytest.mark.asyncio
async def test_urun_gorsel_deposu_kaydi_ve_tur_dogrulamasi(tmp_path) -> None:
    depo = UrunGorselDeposu(tmp_path)

    dosya_adi, yol = await depo.kaydet(
        _yukleme("urun.png", "image/png", _BIR_PIXEL_PNG)
    )

    assert yol == f"/api/medya/urunler/{dosya_adi}"
    assert (tmp_path / dosya_adi).read_bytes() == _BIR_PIXEL_PNG

    await depo.sil(dosya_adi)
    assert not (tmp_path / dosya_adi).exists()

    with pytest.raises(AppException) as hata:
        await depo.kaydet(_yukleme("urun.svg", "image/svg+xml", b"<svg/>"))
    assert hata.value.status_code == 415


@pytest.mark.asyncio
async def test_urun_gorsel_deposu_imza_uyusmazligini_reddeder(tmp_path) -> None:
    depo = UrunGorselDeposu(tmp_path)

    with pytest.raises(AppException) as hata:
        await depo.kaydet(_yukleme("urun.png", "image/png", b"not an image"))

    assert hata.value.status_code == 415


@pytest.mark.asyncio
async def test_urun_gorsel_deposu_boza_gorsel_dosyalarini_reddeder(tmp_path) -> None:
    depo = UrunGorselDeposu(tmp_path)

    with pytest.raises(AppException) as hata:
        await depo.kaydet(
            _yukleme("urun.png", "image/png", b"\x89PNG\r\n\x1a\nbozuk")
        )

    assert hata.value.status_code == 415
