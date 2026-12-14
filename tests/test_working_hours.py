async def test_create_working_hour(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    response = await client.post(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours",
        json={"weekday": 0, "start_time": "09:00", "end_time": "12:00"},
        headers=headers,
    )

    assert response.status_code == 201, response.text
    assert response.json()["start_time"] == "09:00:00"


async def test_create_working_hour_not_owner(
    client, auth_headers, create_business, create_professional
):
    owner = await auth_headers()
    not_owner = await auth_headers("notowner@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    response = await client.post(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours",
        json={"weekday": 0, "start_time": "09:00", "end_time": "12:00"},
        headers=not_owner,
    )

    assert response.status_code == 403


async def test_create_working_hour_another_professional(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business1 = await create_business(headers)
    business2 = await create_business(headers, name="Business 2")
    await create_professional(business1["id"], headers)
    professional = await create_professional(business2["id"], headers)
    response = await client.post(
        f"/businesses/{business1['id']}/professionals/{professional['id']}/working-hours",
        json={"weekday": 0, "start_time": "09:00", "end_time": "12:00"},
        headers=headers,
    )

    assert response.status_code == 404


async def test_create_working_hour_start_after_end(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    response = await client.post(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours",
        json={"weekday": 0, "start_time": "12:00", "end_time": "09:00"},
        headers=headers,
    )

    assert response.status_code == 422


async def test_create_working_hour_overlap(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    await create_working_hour(
        business["id"],
        professional["id"],
        headers,
        start_time="08:00",
        end_time="13:00",
    )
    response = await client.post(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours",
        json={"weekday": 0, "start_time": "09:00", "end_time": "12:00"},
        headers=headers,
    )

    assert response.status_code == 409


async def test_create_working_hour_tight(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    await create_working_hour(
        business["id"],
        professional["id"],
        headers,
        start_time="08:00",
        end_time="12:00",
    )
    response = await client.post(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours",
        json={"weekday": 0, "start_time": "12:00", "end_time": "18:00"},
        headers=headers,
    )

    assert response.status_code == 201


async def test_get_working_hour(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    working_hour = await create_working_hour(
        business["id"], professional["id"], headers
    )

    response = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours/{working_hour['id']}"
    )

    assert response.status_code == 200


async def test_get_unexistent_working_hour(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours/9999"
    )

    assert response.status_code == 404


async def test_get_working_hour_from_another_professional(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional1 = await create_professional(
        business["id"], headers, name="Check Name"
    )
    professional2 = await create_professional(business["id"], headers)
    working_hour = await create_working_hour(
        business["id"], professional2["id"], headers
    )

    response = await client.get(
        f"/businesses/{business['id']}/professionals/{professional1['id']}/working-hours/{working_hour['id']}"
    )

    assert response.status_code == 404


async def test_list_working_hour(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    await create_working_hour(business["id"], professional["id"], headers)
    await create_working_hour(
        business["id"],
        professional["id"],
        headers,
        start_time="15:00",
        end_time="20:00",
    )

    response = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours"
    )

    assert response.status_code == 200
    assert response.json()[0]["start_time"] == "09:00:00"
    assert response.json()[1]["start_time"] == "15:00:00"


async def test_list_working_hour_one_weekday(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    await create_working_hour(business["id"], professional["id"], headers)
    await create_working_hour(business["id"], professional["id"], headers, weekday=2)
    await create_working_hour(
        business["id"],
        professional["id"],
        headers,
        start_time="15:00",
        end_time="19:00",
    )

    response = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours",
        params={"weekday": 0},
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_update_working_hour(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    working_hour = await create_working_hour(
        business["id"], professional["id"], headers
    )

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours/{working_hour['id']}",
        json={"start_time": "11:00"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["start_time"] == "11:00:00"


async def test_update_working_hour_without_change(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    working_hour = await create_working_hour(
        business["id"], professional["id"], headers
    )

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours/{working_hour['id']}",
        json={},
        headers=headers,
    )

    assert response.status_code == 200


async def test_update_working_hour_changing_weekday_and_overlaping(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    working_hour1 = await create_working_hour(
        business["id"], professional["id"], headers
    )
    await create_working_hour(business["id"], professional["id"], headers, weekday=1)

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours/{working_hour1['id']}",
        json={"start_time": "10:00", "end_time": "15:00", "weekday": 1},
        headers=headers,
    )

    assert response.status_code == 409


async def test_update_working_hour_changing_end_before_start(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    working_hour = await create_working_hour(
        business["id"], professional["id"], headers
    )

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours/{working_hour['id']}",
        json={"end_time": "07:00"},
        headers=headers,
    )

    assert response.status_code == 422


async def test_update_working_hour_not_owner(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    owner = await auth_headers()
    not_owner = await auth_headers("notowner@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    working_hour = await create_working_hour(business["id"], professional["id"], owner)

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours/{working_hour['id']}",
        json={"end_time": "18:00"},
        headers=not_owner,
    )

    assert response.status_code == 403


async def test_update_unexistent_working_hours(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours/9999",
        headers=headers,
    )

    assert response.status_code == 404


async def test_delete_working_hour_and_get(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)
    working_hour = await create_working_hour(
        business["id"], professional["id"], headers
    )

    response_delete = await client.delete(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours/{working_hour['id']}",
        headers=headers,
    )

    assert response_delete.status_code == 204

    response_get = await client.get(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours/{working_hour['id']}",
        headers=headers,
    )

    assert response_get.status_code == 404


async def test_delete_working_hour_not_owner(
    client, auth_headers, create_business, create_professional, create_working_hour
):
    owner = await auth_headers()
    not_owner = await auth_headers("notowner@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    working_hour = await create_working_hour(business["id"], professional["id"], owner)

    response = await client.delete(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours/{working_hour['id']}",
        headers=not_owner,
    )

    assert response.status_code == 403


async def test_delete_unexistent_working_hour(
    client, auth_headers, create_business, create_professional
):
    headers = await auth_headers()
    business = await create_business(headers)
    professional = await create_professional(business["id"], headers)

    response = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}/working-hours/9999",
        headers=headers,
    )

    assert response.status_code == 404
