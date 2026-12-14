async def test_create_service(auth_headers, create_business, create_service):
    headers = await auth_headers()
    business = await create_business(headers)
    response = await create_service(business["id"], headers, name="Service Test")

    assert response["name"] == "Service Test"


async def test_create_service_duplicate_name(client, auth_headers, create_business):
    headers = await auth_headers()
    business = await create_business(headers)

    response1 = await client.post(
        f"/businesses/{business['id']}/services",
        json={"name": "Test Service", "duration_minutes": 30, "price_amount": "40.00"},
        headers=headers,
    )
    assert response1.status_code == 201

    response2 = await client.post(
        f"/businesses/{business['id']}/services",
        json={"name": "Test Service", "duration_minutes": 45, "price_amount": "50.00"},
        headers=headers,
    )
    assert response2.status_code == 409


async def test_create_service_another_owner(client, auth_headers, create_business):
    owner = await auth_headers()
    not_owner = await auth_headers("notowner@email.com")
    business = await create_business(owner)

    response = await client.post(
        f"/businesses/{business['id']}/services",
        json={"name": "Test Service", "duration_minutes": 30, "price_amount": "40.00"},
        headers=not_owner,
    )
    assert response.status_code == 403


async def test_create_service_zero_duration(client, auth_headers, create_business):
    headers = await auth_headers()
    business = await create_business(headers)

    response = await client.post(
        f"/businesses/{business['id']}/services",
        json={"name": "Test Service", "duration_minutes": 0, "price_amount": "40.00"},
        headers=headers,
    )

    assert response.status_code == 422


async def test_create_service_negative_price(client, auth_headers, create_business):
    headers = await auth_headers()
    business = await create_business(headers)

    response = await client.post(
        f"/businesses/{business['id']}/services",
        json={"name": "Test Service", "duration_minutes": 30, "price_amount": "-10.00"},
        headers=headers,
    )
    assert response.status_code == 422


async def test_get_service(client, auth_headers, create_business, create_service):
    headers = await auth_headers()
    business = await create_business(headers)
    service = await create_service(business["id"], headers)

    response = await client.get(
        f"/businesses/{business['id']}/services/{service['id']}"
    )

    assert response.status_code == 200


async def test_get_unexistent_service(client, auth_headers, create_business):
    headers = await auth_headers()
    business = await create_business(headers)

    response = await client.get(f"/businesses/{business['id']}/services/999")

    assert response.status_code == 404


async def test_get_service_from_other_business(
    client, auth_headers, create_business, create_service
):
    headers = await auth_headers()
    business1 = await create_business(headers, name="Business 1")
    business2 = await create_business(headers, name="Business 2")

    service1 = await create_service(business1["id"], headers, name="Service 1")

    response = await client.get(
        f"/businesses/{business2['id']}/services/{service1['id']}"
    )

    assert response.status_code == 404


async def test_get_service_only_one_business(
    client, auth_headers, create_business, create_service
):
    headers = await auth_headers()
    business1 = await create_business(headers, name="Business 1")
    business2 = await create_business(headers, name="Business 2")

    await create_service(business1["id"], headers, name="Service")
    await create_service(business2["id"], headers, name="Service")

    response = await client.get(f"/businesses/{business1['id']}/services")

    assert response.status_code == 200
    assert len(response.json()) == 1


async def test_update_lower_case_name(
    client, auth_headers, create_business, create_service
):
    headers = await auth_headers()
    business = await create_business(headers)
    service = await create_service(business["id"], headers, name="Test Service")

    response = await client.patch(
        f"/businesses/{business['id']}/services/{service['id']}",
        json={"name": "test service"},
        headers=headers,
    )

    assert response.status_code == 200


async def test_update_name_used_in_another_business(
    client, auth_headers, create_business, create_service
):
    headers = await auth_headers()
    business1 = await create_business(headers)
    business2 = await create_business(headers)
    await create_service(business1["id"], headers, name="New Service")
    service = await create_service(business2["id"], headers)

    response = await client.patch(
        f"/businesses/{business2['id']}/services/{service['id']}",
        json={"name": "New Service"},
        headers=headers,
    )

    assert response.status_code == 200


async def test_update_services_with_the_same_name(
    client, auth_headers, create_business, create_service
):
    headers = await auth_headers()
    business = await create_business(headers)
    service = await create_service(business["id"], headers, name="Service")
    await create_service(business["id"], headers, name="Service Update")

    response = await client.patch(
        f"/businesses/{business['id']}/services/{service['id']}",
        json={"name": "Service Update"},
        headers=headers,
    )

    assert response.status_code == 409


async def test_update_service_not_onwer(
    client, auth_headers, create_business, create_service
):
    owner = await auth_headers()
    not_owner = await auth_headers("notowner@email.com")
    business = await create_business(owner)
    service = await create_service(business["id"], owner)

    response = await client.patch(
        f"/businesses/{business['id']}/services/{service['id']}",
        json={"name": "New Service"},
        headers=not_owner,
    )

    assert response.status_code == 403


async def test_delete_service_and_get(
    client, auth_headers, create_business, create_service
):
    headers = await auth_headers()
    business = await create_business(headers)
    service = await create_service(business["id"], headers)

    response_delete = await client.delete(
        f"/businesses/{business['id']}/services/{service['id']}", headers=headers
    )

    assert response_delete.status_code == 204

    response_get = await client.get(
        f"/businesses/{business['id']}/services/{service['id']}"
    )

    assert response_get.status_code == 404


async def test_delete_not_owner(client, auth_headers, create_business, create_service):
    owner = await auth_headers()
    not_onwer = await auth_headers("notowner@email.com")
    business = await create_business(owner)
    service = await create_service(business["id"], owner)

    response = await client.delete(
        f"/businesses/{business['id']}/services/{service['id']}", headers=not_onwer
    )

    assert response.status_code == 403
