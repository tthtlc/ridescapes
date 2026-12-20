"""Small request helpers shared by API tests."""

from __future__ import annotations

from httpx import AsyncClient

from tests.factories import PASSWORD


async def login(client: AsyncClient, email: str, password: str = PASSWORD) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password, "client_type": "mobile"},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
