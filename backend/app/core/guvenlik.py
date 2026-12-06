from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import get_settings


_parola_yoneticisi = PasswordHasher()
ERISIM_BOSTA_KALMA_DAKIKASI = 30


def parola_hashle(parola: str) -> str:
    return _parola_yoneticisi.hash(parola)


def parola_dogrula(parola_hashi: str, parola: str) -> bool:
    try:
        return _parola_yoneticisi.verify(parola_hashi, parola)
    except (InvalidHashError, VerifyMismatchError):
        return False


def erisim_tokeni_olustur(kullanici_id: UUID) -> tuple[str, int]:
    ayarlar = get_settings()
    gecerlilik_suresi = timedelta(minutes=ERISIM_BOSTA_KALMA_DAKIKASI)
    simdi = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(kullanici_id),
        "iat": simdi,
        "exp": simdi + gecerlilik_suresi,
        "jti": str(uuid4()),
        "token_turu": "erisim",
    }
    token = jwt.encode(
        payload,
        ayarlar.auth_secret_key.get_secret_value(),
        algorithm="HS256",
    )
    return token, int(gecerlilik_suresi.total_seconds())


def erisim_tokenini_coz(token: str) -> UUID:
    ayarlar = get_settings()
    payload = jwt.decode(
        token,
        ayarlar.auth_secret_key.get_secret_value(),
        algorithms=["HS256"],
        options={
            "require": ["sub", "iat", "exp", "jti", "token_turu"],
        },
    )
    if payload.get("token_turu") != "erisim":
        raise jwt.InvalidTokenError("Geçersiz token türü.")
    kullanici_kimligi = payload.get("sub")
    if not isinstance(kullanici_kimligi, str):
        raise jwt.InvalidTokenError("Geçersiz kullanıcı kimliği.")
    try:
        return UUID(kullanici_kimligi)
    except ValueError as error:
        raise jwt.InvalidTokenError("Geçersiz kullanıcı kimliği.") from error
