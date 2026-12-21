from datetime import datetime


async def test_create_time_off(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response = await client.post(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off",
        json={
            "start_time": "2026-12-16T09:00:00-03:00",
            "end_time": "2026-12-18T18:00:00-03:00",
            "reason": "Atestado médico",
        },
        headers=headers,
    )

    assert response.status_code == 201


async def test_create_time_off_no_timezone(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response = await client.post(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off",
        json={
            "start_time": "2026-12-16T09:00:00",
            "end_time": "2026-12-18T18:00:00",
            "reason": "Atestado médico",
        },
        headers=headers,
    )

    assert response.status_code == 422


async def test_create_time_off_end_before_start(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response = await client.post(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off",
        json={
            "start_time": "2026-12-16T09:00:00-03:00",
            "end_time": "2026-12-10T18:00:00-03:00",
            "reason": "Atestado médico",
        },
        headers=headers,
    )

    assert response.status_code == 422


async def test_get_time_off_without_login(
    client, auth_headers, create_business, create_professional, create_time_off
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    time_off = await create_time_off(business["id"], professional["id"], headers)

    response = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off/{time_off['id']}"
    )

    assert response.status_code == 401


async def test_get_unexistent_time_off(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off/9999",
        headers=headers,
    )

    assert response.status_code == 404


async def test_get_time_off_from_another_professional(
    client, auth_headers, create_business, create_professional, create_time_off
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional1 = await create_professional(business["id"], headers)
    professional2 = await create_professional(business["id"], headers)
    time_off = await create_time_off(business["id"], professional1["id"], headers)

    response = await client.get(
        f"/businesses/{business['id']}/professionals/{professional2['id']}/time-off/{time_off['id']}",
        headers=headers,
    )

    assert response.status_code == 404


async def test_list_time_off(
    client, auth_headers, create_business, create_professional, create_time_off
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    await create_time_off(business["id"], professional["id"], headers)
    await create_time_off(
        business["id"],
        professional["id"],
        headers,
        start_time="2026-10-11T09:00:00-03:00",
        end_time="2026-11-11T18:00:00-03:00",
        reason="Férias",
    )

    response = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off",
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.json()[0]["reason"] == "Férias"


async def test_get_time_off_not_owner(
    client, auth_headers, create_business, create_professional, create_time_off
):
    owner = await auth_headers()
    not_onwer = await auth_headers("notowner@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    time_off = await create_time_off(business["id"], professional["id"], owner)

    response = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off/{time_off['id']}",
        headers=not_onwer,
    )

    assert response.status_code == 403


async def test_update_time_off(
    client, auth_headers, create_business, create_professional, create_time_off
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    time_off = await create_time_off(business["id"], professional["id"], headers)

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off/{time_off['id']}",
        json={"start_time": "2026-12-15T09:00:00-03:00"},
        headers=headers,
    )

    assert response.status_code == 200


async def test_update_time_off_changing_end_before_start(
    client, auth_headers, create_business, create_professional, create_time_off
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    time_off = await create_time_off(business["id"], professional["id"], headers)

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off/{time_off['id']}",
        json={"end_time": "2026-12-15T09:00:00-03:00"},
        headers=headers,
    )

    assert response.status_code == 422


async def test_update_time_off_not_owner(
    client, auth_headers, create_business, create_professional, create_time_off
):
    owner = await auth_headers()
    not_owner = await auth_headers("notowner@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    time_off = await create_time_off(business["id"], professional["id"], owner)

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off/{time_off['id']}",
        json={"end_time": "2026-12-22T09:00:00-03:00"},
        headers=not_owner,
    )

    assert response.status_code == 403


async def test_update_time_off_only_reason(
    client, auth_headers, create_business, create_professional, create_time_off
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    time_off = await create_time_off(business["id"], professional["id"], headers)

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off/{time_off['id']}",
        json={"reason": "Folga"},
        headers=headers,
    )

    data = response.json()

    assert response.status_code == 200
    assert data["reason"] == "Folga"
    assert datetime.fromisoformat(data["start_time"]) == datetime.fromisoformat(
        time_off["start_time"]
    )


async def test_update_unexistent_time_off(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off/9999",
        json={"end_time": "2026-12-22T09:00:00-03:00"},
        headers=headers,
    )

    assert response.status_code == 404


async def test_delete_time_off_and_get(
    client, auth_headers, create_business, create_professional, create_time_off
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    time_off = await create_time_off(business["id"], professional["id"], headers)

    response_delete = await client.delete(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off/{time_off['id']}",
        headers=headers,
    )

    assert response_delete.status_code == 204

    response_get = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off/{time_off['id']}",
        headers=headers,
    )

    assert response_get.status_code == 404


async def test_delete_time_off_not_owner(
    client, auth_headers, create_business, create_professional, create_time_off
):
    owner = await auth_headers()
    not_owner = await auth_headers("notowner@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    time_off = await create_time_off(business["id"], professional["id"], owner)

    response = await client.delete(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off/{time_off['id']}",
        headers=not_owner,
    )

    assert response.status_code == 403


async def test_delete_unexistent_time_off(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response = await client.delete(
        f"/businesses/{business['id']}/professionals/{professional['id']}/time-off/9999",
        headers=headers,
    )

    assert response.status_code == 404
