from typing import Any

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient) -> None:
    register_data = {
        "email": "newuser@example.com",
        "password": "SecurePassword123",
        "name": "New User",
    }

    response = await client.post("/api/v1/auth/register", json=register_data)
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data

    login_data = {"email": "newuser@example.com", "password": "SecurePassword123"}
    response = await client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data


@pytest.mark.asyncio
async def test_create_organization(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    org_data = {"name": "My New Company"}
    response = await client.post(
        "/api/v1/organizations", json=org_data, headers=auth_headers
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "My New Company"
    assert "id" in data
    assert "created_at" in data


@pytest.mark.asyncio
async def test_get_organizations(
    client: AsyncClient, auth_headers: dict[str, str], test_organization: dict[str, Any]
) -> None:
    response = await client.get("/api/v1/organizations/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    assert data[0]["organization"]["id"] == test_organization["id"]


@pytest.mark.asyncio
async def test_contact_crud(
    client: AsyncClient, auth_headers: dict[str, str], test_organization: dict[str, Any]
) -> None:
    headers = {**auth_headers, "X-Organization-Id": str(test_organization["id"])}


    contact_data = {
        "name": "John Doe",
        "email": "john@example.com",
        "phone": "+1234567890",
    }
    response = await client.post("/api/v1/contacts", json=contact_data, headers=headers)
    assert response.status_code == 201
    contact = response.json()
    assert contact["name"] == "John Doe"
    contact_id = contact["id"]

    response = await client.get(f"/api/v1/contacts/{contact_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["id"] == contact_id

    update_data = {"name": "Jane Doe"}
    response = await client.patch(
        f"/api/v1/contacts/{contact_id}", json=update_data, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Jane Doe"

    response = await client.get("/api/v1/contacts", headers=headers)
    assert response.status_code == 200
    contacts = response.json()
    assert len(contacts) > 0


@pytest.mark.asyncio
async def test_deal_workflow(
    client: AsyncClient, auth_headers: dict[str, str], test_organization: dict[str, Any]
) -> None:
    headers = {**auth_headers, "X-Organization-Id": str(test_organization["id"])}

    contact_data = {"name": "Client", "email": "client@example.com"}
    response = await client.post("/api/v1/contacts", json=contact_data, headers=headers)
    assert response.status_code == 201
    contact_id = response.json()["id"]

    deal_data = {
        "contact_id": contact_id,
        "title": "Website Redesign",
        "amount": 10000.0,
        "currency": "USD",
    }
    response = await client.post("/api/v1/deals", json=deal_data, headers=headers)
    assert response.status_code == 201
    deal = response.json()
    assert deal["title"] == "Website Redesign"
    assert deal["status"] == "new"
    deal_id = deal["id"]

    update_data = {"status": "in_progress", "stage": "proposal"}
    response = await client.patch(
        f"/api/v1/deals/{deal_id}", json=update_data, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"

    response = await client.get(f"/api/v1/deals/{deal_id}/activities", headers=headers)
    assert response.status_code == 200
    activities = response.json()
    assert len(activities) > 0


@pytest.mark.asyncio
async def test_task_creation(
    client: AsyncClient, auth_headers: dict[str, str], test_organization: dict[str, Any]
) -> None:
    headers = {**auth_headers, "X-Organization-Id": str(test_organization["id"])}

    contact_data = {"name": "Client", "email": "client@example.com"}
    response = await client.post("/api/v1/contacts", json=contact_data, headers=headers)
    contact_id = response.json()["id"]

    deal_data = {
        "contact_id": contact_id,
        "title": "Deal",
        "amount": 5000.0,
        "currency": "USD",
    }
    response = await client.post("/api/v1/deals", json=deal_data, headers=headers)
    deal_id = response.json()["id"]

    from datetime import date, timedelta

    future_date = (date.today() + timedelta(days=7)).isoformat()
    task_data = {
        "deal_id": deal_id,
        "title": "Follow up call",
        "description": "Call client to discuss proposal",
        "due_date": future_date,
    }
    response = await client.post("/api/v1/tasks", json=task_data, headers=headers)
    assert response.status_code == 201
    task = response.json()
    assert task["title"] == "Follow up call"
    assert task["is_done"] is False


@pytest.mark.asyncio
async def test_analytics_endpoints(
    client: AsyncClient, auth_headers: dict[str, str], test_organization: dict[str, Any]
) -> None:
    headers = {**auth_headers, "X-Organization-Id": str(test_organization["id"])}

    response = await client.get("/api/v1/analytics/deals/summary", headers=headers)
    assert response.status_code == 200
    summary = response.json()
    assert "by_status" in summary
    assert "won_average_amount" in summary
    assert "new_deals_last_30_days" in summary

    response = await client.get("/api/v1/analytics/deals/funnel", headers=headers)
    assert response.status_code == 200
    funnel = response.json()
    assert "stages" in funnel


@pytest.mark.asyncio
async def test_unauthorized_access(client: AsyncClient) -> None:
    response = await client.get("/api/v1/contacts")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_missing_organization_header(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    response = await client.get("/api/v1/contacts", headers=auth_headers)
    assert response.status_code == 400
