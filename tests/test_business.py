async def test_create_business(client, auth_headers):
    headers = await auth_headers()
    response = await client.post(
        "/businesses",
        json={
            "name": "Test Business",
            "slug": "test-business",
            "timezone": "America/Sao_Paulo",
        },
        headers=headers,
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Test Business"


async def test_create_business_slug_conflict(client, auth_headers):
    headers = await auth_headers()
    await client.post(
        "/businesses",
        json={
            "name": "Test Business",
            "slug": "ex-business",
            "timezone": "America/Sao_Paulo",
        },
        headers=headers,
    )
    response = await client.post(
        "/businesses",
        json={
            "name": "Another Business",
            "slug": "ex-business",
            "timezone": "America/Sao_Paulo",
        },
        headers=headers,
    )

    assert response.status_code == 409


async def test_empty_business_name(client, auth_headers):
    headers = await auth_headers()

    response = await client.post(
        "/businesses",
        json={"name": "", "slug": "test-businessss", "timezone": "America/Sao_Paulo"},
        headers=headers,
    )

    assert response.status_code == 422


async def test_business_without_login(client):
    response = await client.post(
        "/businesses", json={"name": "Test Business", "timezone": "America/Sao_Paulo"}
    )

    assert response.status_code == 401


async def test_slugfy_two_businesses(client, auth_headers):
    headers = await auth_headers()
    await client.post(
        "/businesses",
        json={"name": "Slug Test", "timezone": "America/Sao_Paulo"},
        headers=headers,
    )
    response = await client.post(
        "/businesses",
        json={"name": "Slug Test", "timezone": "America/Sao_Paulo"},
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["slug"] == "slug-test-2"


async def test_get_business(client, auth_headers):
    headers = await auth_headers()
    create_response = await client.post(
        "/businesses",
        json={"name": "Test Business", "timezone": "America/Sao_Paulo"},
        headers=headers,
    )

    assert create_response.status_code == 201

    business_id = create_response.json()["id"]
    response = await client.get(f"/businesses/{business_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Test Business"


async def test_get_nonexistent_business(client):
    response = await client.get("/businesses/9999")

    assert response.status_code == 404


async def test_list_businesses_limited(client, auth_headers):
    headers = await auth_headers()
    for i in range(2):
        await client.post(
            "/businesses",
            json={
                "name": f"Business {i}",
                "slug": f"business-{i}",
                "timezone": "America/Sao_Paulo",
            },
            headers=headers,
        )

    response = await client.get("/businesses?limit=1&offset=0")
    response2 = await client.get("/businesses?limit=1&offset=1")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Business 0"
    assert response2.json()[0]["name"] == "Business 1"


async def test_update_only_business_name(client, auth_headers):
    headers = await auth_headers()
    create_response = await client.post(
        "/businesses",
        json={"name": "Test Business", "timezone": "America/Sao_Paulo"},
        headers=headers,
    )
    original_slug = create_response.json()["slug"]
    business_id = create_response.json()["id"]
    response = await client.patch(
        f"/businesses/{business_id}", json={"name": "Updated Business"}, headers=headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Business"
    assert response.json()["slug"] == original_slug


async def test_update_business_own_slug(client, auth_headers):
    headers = await auth_headers()
    create_response = await client.post(
        "/businesses",
        json={"name": "Test", "slug": "my-slug", "timezone": "America/Sao_Paulo"},
        headers=headers,
    )

    business_id = create_response.json()["id"]

    response = await client.patch(
        f"/businesses/{business_id}", json={"slug": "my-slug"}, headers=headers
    )

    assert response.status_code == 200


async def test_update_business_slug_conflict(client, auth_headers):
    headers = await auth_headers()
    create_response = await client.post(
        "/businesses",
        json={
            "name": "Test Business",
            "slug": "test-test",
            "timezone": "America/Sao_Paulo",
        },
        headers=headers,
    )
    business_id = create_response.json()["id"]
    await client.post(
        "/businesses",
        json={
            "name": "Test Business 2",
            "slug": "test-test-2",
            "timezone": "America/Sao_Paulo",
        },
        headers=headers,
    )
    response = await client.patch(
        f"/businesses/{business_id}", json={"slug": "test-test-2"}, headers=headers
    )

    assert response.status_code == 409


async def test_update_business_not_owned(client, auth_headers):
    headers = await auth_headers()
    create_response = await client.post(
        "/businesses",
        json={
            "name": "test business",
            "slug": "test-business",
            "timezone": "America/Sao_Paulo",
        },
        headers=headers,
    )
    business_id = create_response.json()["id"]
    headers2 = await auth_headers("another@example.com")
    response = await client.patch(
        f"/businesses/{business_id}",
        json={"name": "Updated Business"},
        headers=headers2,
    )

    assert response.status_code == 403


async def test_delete_business_and_get_details(client, auth_headers):
    headers = await auth_headers()
    create_response = await client.post(
        "/businesses",
        json={"name": "Test Business", "timezone": "America/Sao_Paulo"},
        headers=headers,
    )
    business_id = create_response.json()["id"]
    response_delete = await client.delete(f"/businesses/{business_id}", headers=headers)

    assert response_delete.status_code == 204

    response_get = await client.get(f"/businesses/{business_id}")

    assert response_get.status_code == 404


async def test_delete_business_not_owned(client, auth_headers):
    headers = await auth_headers()
    create_response = await client.post(
        "/businesses",
        json={"name": "Test Business", "timezone": "America/Sao_Paulo"},
        headers=headers,
    )
    business_id = create_response.json()["id"]

    headers2 = await auth_headers("client@test.com")
    response = await client.delete(f"/businesses/{business_id}", headers=headers2)

    assert response.status_code == 403
