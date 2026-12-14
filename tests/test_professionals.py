async def test_create_professional(auth_headers, create_business, create_professional):
    headers = await auth_headers()
    business = await create_business(headers)
    response = await create_professional(
        business["id"], headers, name="New Professional"
    )

    assert response["name"] == "New Professional"


async def test_create_professional_not_owner(client, auth_headers, create_business):
    owner = await auth_headers()
    not_owner = await auth_headers("notowner@example.com")
    business = await create_business(owner)

    response = await client.post(
        f"/businesses/{business['id']}/professionals",
        json={"name": "Test"},
        headers=not_owner,
    )

    assert response.status_code == 403


async def test_get_professional(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}"
    )

    assert response.status_code == 200


async def test_get_unexistent_professional(client, auth_headers, create_business):
    headers = await auth_headers()
    business = await create_business(headers)

    response = await client.get(f"/businesses/{business['id']}/professionals/9999")

    assert response.status_code == 404


async def test_get_professional_from_another_business(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business1 = await create_business(headers, name="Business 1")
    business2 = await create_business(headers, name="Business 2")
    professional = await create_professional(business1["id"], headers)

    response = await client.get(
        f"/businesses/{business2['id']}/professionals/{professional['id']}"
    )

    assert response.status_code == 404


async def test_get_professional_only_one_business(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business1 = await create_business(headers, name="Business 1")
    business2 = await create_business(headers, name="Business 2")
    await create_professional(business1["id"], headers)
    await create_professional(business2["id"], headers, name="Test")

    response = await client.get(f"/businesses/{business1['id']}/professionals")

    assert response.status_code == 200
    assert len(response.json()) == 1, response.text


async def test_update_professional_bio_null(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(
        business["id"], headers, bio="Great Example"
    )

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}",
        json={"bio": None},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["bio"] is None


async def test_update_professional_name_null(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}",
        json={"name": None},
        headers=headers,
    )

    assert response.status_code == 422


async def test_update_professional_not_owner(
    client, auth_headers, create_business, create_professional
):
    owner = await auth_headers()
    not_owner = await auth_headers("notowner@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}",
        json={"name": "New Name"},
        headers=not_owner,
    )

    assert response.status_code == 403


async def test_delete_professional_and_get(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response_delete = await client.delete(
        f"/businesses/{business['id']}/professionals/{professional['id']}",
        headers=headers,
    )

    assert response_delete.status_code == 204

    response_get = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}"
    )

    assert response_get.status_code == 404


async def test_delete_professional_not_owner(
    client, auth_headers, create_business, create_professional
):
    owner = await auth_headers()
    not_owner = await auth_headers("notowner@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)

    response = await client.delete(
        f"/businesses/{business['id']}/professionals/{professional['id']}",
        headers=not_owner,
    )

    assert response.status_code == 403
