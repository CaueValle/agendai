async def test_create_professional_service(
    client, auth_headers, create_business, create_professional, create_service
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    service = await create_service(business["id"], headers)

    response = await client.post(
        f"/businesses/{business['id']}/professionals/{professional['id']}/services",
        json={"service_id": service["id"]},
        headers=headers,
    )

    assert response.status_code == 201


async def test_create_professional_service_not_owner(
    client, auth_headers, create_business, create_professional, create_service
):
    owner = await auth_headers()
    not_owner = await auth_headers("notowner@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    service = await create_service(business["id"], owner)

    response = await client.post(
        f"/businesses/{business['id']}/professionals/{professional['id']}/services",
        json={"service_id": service["id"]},
        headers=not_owner,
    )

    assert response.status_code == 403


async def test_create_professional_service_professional_from_different_business(
    client, auth_headers, create_business, create_professional, create_service
):
    headers = await auth_headers()
    business1 = await create_business(headers)
    business2 = await create_business(headers, name="Business 2")
    await create_professional(business1["id"], headers)
    professional = await create_professional(business2["id"], headers)
    service = await create_service(business1["id"], headers)

    response = await client.post(
        f"/businesses/{business1['id']}/professionals/{professional['id']}/services",
        json={"service_id": service["id"]},
        headers=headers,
    )

    assert response.status_code == 404


async def test_create_professional_service_not_owned_service_in_business(
    client, auth_headers, create_business, create_professional, create_service
):
    headers = await auth_headers()
    business1 = await create_business(headers)
    business2 = await create_business(headers, name="Business 2")
    professional = await create_professional(business1["id"], headers)
    service = await create_service(business2["id"], headers)

    response = await client.post(
        f"/businesses/{business1['id']}/professionals/{professional['id']}/services",
        json={"service_id": service["id"]},
        headers=headers,
    )

    assert response.status_code == 404


async def test_create_professional_service_duplicated(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    service = await create_service(business["id"], headers)
    await create_professional_service(
        business["id"], professional["id"], service["id"], headers
    )

    response = await client.post(
        f"/businesses/{business['id']}/professionals/{professional['id']}/services",
        json={"service_id": service["id"]},
        headers=headers,
    )

    assert response.status_code == 409


async def test_list_professional_service(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional1 = await create_professional(business["id"], headers)
    professional2 = await create_professional(business["id"], headers, name="Claudio")
    service1 = await create_service(business["id"], headers)
    service2 = await create_service(business["id"], headers, name="Barba")
    await create_professional_service(
        business["id"], professional1["id"], service1["id"], headers
    )
    await create_professional_service(
        business["id"], professional1["id"], service2["id"], headers
    )
    await create_professional_service(
        business["id"], professional2["id"], service1["id"], headers
    )

    response = await client.get(
        f"/businesses/{business['id']}/professionals/{professional1['id']}/services"
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_list_professional_service_another_business(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
):
    headers = await auth_headers()
    business1 = await create_business(headers)
    business2 = await create_business(headers)
    professional = await create_professional(business1["id"], headers)
    service1 = await create_service(business1["id"], headers)
    service2 = await create_service(business1["id"], headers, name="Barba")
    await create_professional_service(
        business1["id"], professional["id"], service1["id"], headers
    )
    await create_professional_service(
        business1["id"], professional["id"], service2["id"], headers
    )

    response = await client.get(
        f"/businesses/{business2['id']}/professionals/{professional['id']}/services"
    )

    assert response.status_code == 404


async def test_delete_professional_service(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    service = await create_service(business["id"], headers)
    await create_professional_service(
        business["id"], professional["id"], service["id"], headers
    )

    response_delete = await client.delete(
        f"/businesses/{business['id']}/professionals/{professional['id']}/services/{service['id']}",
        headers=headers,
    )

    assert response_delete.status_code == 204

    response_get = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}/services",
        headers=headers,
    )

    assert response_get.status_code == 200
    assert len(response_get.json()) == 0


async def test_delete_professional_service_not_owner(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
):
    owner = await auth_headers()
    not_owner = await auth_headers("notowner@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    service = await create_service(business["id"], owner)
    await create_professional_service(
        business["id"], professional["id"], service["id"], owner
    )

    response = await client.delete(
        f"/businesses/{business['id']}/professionals/{professional['id']}/services/{service['id']}",
        headers=not_owner,
    )

    assert response.status_code == 403


async def test_delete_unexistent_professional_service(
    client,
    auth_headers,
    create_business,
    create_professional,
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response = await client.delete(
        f"/businesses/{business['id']}/professionals/{professional['id']}/services/9999",
        headers=headers,
    )

    assert response.status_code == 404
