import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app.api.dependencies import gerektir_roller


def _request_with_active_role(role_code: str) -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/yonetim/kategoriler",
            "headers": [(b"x-aktif-rol", role_code.encode("ascii"))],
        }
    )


def _multi_role_user():
    class Role:
        def __init__(self, code: str) -> None:
            self.kod = code
            self.aktif_mi = True

    class User:
        roller = [Role("YONETICI"), Role("MUDUR")]

    return User()


@pytest.mark.asyncio
async def test_active_role_must_be_authorized_for_endpoint() -> None:
    check_role = gerektir_roller("YONETICI")

    with pytest.raises(HTTPException) as error:
        await check_role(_request_with_active_role("MUDUR"), _multi_role_user())

    assert error.value.status_code == 403


@pytest.mark.asyncio
async def test_assigned_active_role_can_use_matching_endpoint() -> None:
    check_role = gerektir_roller("MUDUR")
    request = _request_with_active_role("MUDUR")

    user = await check_role(request, _multi_role_user())

    assert request.state.aktif_rol == "MUDUR"
    assert user is not None
