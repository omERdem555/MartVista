import pytest
from httpx import ASGITransport, AsyncClient

from app.core.rate_limit import InMemoryRateLimiter, RateLimitRule
from app.main import app


async def test_rate_limiter_rejects_excess_requests_and_releases_successes() -> None:
    limiter = InMemoryRateLimiter()
    rule = RateLimitRule(2, 60, "Daha sonra deneyin.")
    key = ("/api/kimlik/giris", "192.0.2.10")

    ilk_istek, ilk_yeniden_dene = await limiter.reserve(key, rule)
    ikinci_istek, ikinci_yeniden_dene = await limiter.reserve(key, rule)
    assert ilk_istek is not None
    assert ilk_yeniden_dene is None
    assert ikinci_istek is not None
    assert ikinci_yeniden_dene is None

    engellenen_istek, bekleme_suresi = await limiter.reserve(key, rule)
    assert engellenen_istek is None
    assert bekleme_suresi is not None and bekleme_suresi > 0

    await limiter.release(key, ilk_istek)
    izin_verilen_istek, yeniden_dene = await limiter.reserve(key, rule)
    assert izin_verilen_istek is not None
    assert yeniden_dene is None


@pytest.mark.asyncio
async def test_login_and_registration_endpoints_return_429_when_limited() -> None:
    transport = ASGITransport(app=app, client=("198.51.100.27", 4321))
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        for _ in range(5):
            cevap = await client.post("/api/kimlik/giris", json={})
            assert cevap.status_code == 422

        giris_siniri = await client.post("/api/kimlik/giris", json={})
        assert giris_siniri.status_code == 429
        assert int(giris_siniri.headers["Retry-After"]) > 0

        for _ in range(5):
            cevap = await client.post("/api/kimlik/kayit", json={})
            assert cevap.status_code == 422

        kayit_siniri = await client.post("/api/kimlik/kayit", json={})
        assert kayit_siniri.status_code == 429
        assert int(kayit_siniri.headers["Retry-After"]) > 0
