import pytest


@pytest.mark.asyncio
async def test_register(client):
    response = await client.post(
        "/api/auth/register",
        json={"email": "test@example.com", "password": "testpass123", "role": "job_seeker"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    await client.post(
        "/api/auth/register",
        json={"email": "dup@example.com", "password": "testpass123"},
    )
    response = await client.post(
        "/api/auth/register",
        json={"email": "dup@example.com", "password": "testpass123"},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_register_short_password(client):
    response = await client.post(
        "/api/auth/register",
        json={"email": "short@example.com", "password": "1234567", "role": "job_seeker"},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_login(client):
    await client.post(
        "/api/auth/register",
        json={"email": "login@example.com", "password": "testpass123"},
    )
    response = await client.post(
        "/api/auth/login",
        json={"email": "login@example.com", "password": "testpass123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data


@pytest.mark.asyncio
async def test_login_invalid_credentials(client):
    response = await client.post(
        "/api/auth/login",
        json={"email": "nonexist@example.com", "password": "wrongpass"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_profile_requires_auth(client):
    response = await client.get("/api/auth/profile")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_company_search(client):
    response = await client.post(
        "/api/companies/search",
        json={"company_name": "测试公司", "mode": "quick"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "company_id" in data
    assert "analysis_id" in data


@pytest.mark.asyncio
async def test_get_company_not_found(client):
    response = await client.get("/api/companies/99999")
    assert response.status_code == 404
