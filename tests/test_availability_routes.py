from datetime import datetime
from zoneinfo import ZoneInfo


async def test_get_availability(
    client,
    auth_headers,
    create_business,
    create_service,
    create_professional,
    create_professional_service,
    create_working_hour,
):
    headers = await auth_headers()
    business = await create_business(headers)
    service = await create_service(business["id"], headers)
    professional = await create_professional(business["id"], headers)
    await create_professional_service(
        business_id=business["id"],
        professional_id=professional["id"],
        service_id=service["id"],
        headers=headers,
    )
    await create_working_hour(
        business["id"],
        professional["id"],
        headers,
        weekday=0,
        start_time="09:00",
        end_time="12:00",
    )

    response = await client.get(
        f"/businesses/{business['id']}/availability",
        params={"service_id": service["id"], "day": "2030-01-07"},
    )

    assert response.status_code == 200, response.text
    data = response.json()
    assert len(data) == 1
    assert data[0]["professional_id"] == professional["id"]

    slots = data[0]["slots"]
    assert len(slots) == 11
    assert datetime.fromisoformat(slots[0]) == datetime(
        2030, 1, 7, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo")
    )


async def test_get_availability_unexistent_business(client):
    response = await client.get(
        "/businesses/9999/availability",
        params={"service_id": 1, "day": "2030-01-07"},
    )

    assert response.status_code == 404


async def test_get_availability_professional_doesnt_do_the_service(
    client,
    auth_headers,
    create_business,
    create_service,
    create_professional,
    create_professional_service,
    create_working_hour,
):
    headers = await auth_headers()
    business = await create_business(headers)
    service1 = await create_service(business["id"], headers)
    service2 = await create_service(business["id"], headers, "New Service")
    professional = await create_professional(business["id"], headers)
    await create_professional_service(
        business_id=business["id"],
        professional_id=professional["id"],
        service_id=service1["id"],
        headers=headers,
    )
    await create_working_hour(
        business["id"],
        professional["id"],
        headers,
        weekday=0,
        start_time="09:00",
        end_time="12:00",
    )

    response = await client.get(
        f"/businesses/{business['id']}/availability",
        params={
            "service_id": service2["id"],
            "day": "2030-01-07",
            "professional_id": professional["id"],
        },
    )

    assert response.status_code == 404


async def test_get_availability_professional_with_time_off(
    client,
    auth_headers,
    create_business,
    create_service,
    create_professional,
    create_professional_service,
    create_working_hour,
    create_time_off,
):
    headers = await auth_headers()
    business = await create_business(headers)
    service = await create_service(business["id"], headers)
    professional = await create_professional(business["id"], headers)
    await create_professional_service(
        business_id=business["id"],
        professional_id=professional["id"],
        service_id=service["id"],
        headers=headers,
    )
    await create_working_hour(
        business["id"],
        professional["id"],
        headers,
        weekday=0,
        start_time="09:00",
        end_time="12:00",
    )
    await create_time_off(
        business["id"],
        professional["id"],
        headers,
        start_time="2030-01-07T08:00:00-03:00",
        end_time="2030-01-07T13:00:00-03:00",
    )

    response = await client.get(
        f"/businesses/{business['id']}/availability",
        params={
            "service_id": service["id"],
            "day": "2030-01-07",
            "professional_id": professional["id"],
        },
    )

    assert response.status_code == 200
    slots = response.json()[0]["slots"]
    assert len(slots) == 0


async def test_get_availability_professional_with_partial_time_off(
    client,
    auth_headers,
    create_business,
    create_service,
    create_professional,
    create_professional_service,
    create_working_hour,
    create_time_off,
):
    headers = await auth_headers()
    business = await create_business(headers)
    service = await create_service(business["id"], headers)
    professional = await create_professional(business["id"], headers)
    await create_professional_service(
        business_id=business["id"],
        professional_id=professional["id"],
        service_id=service["id"],
        headers=headers,
    )
    await create_working_hour(
        business["id"],
        professional["id"],
        headers,
        weekday=0,
        start_time="09:00",
        end_time="12:00",
    )
    await create_time_off(
        business["id"],
        professional["id"],
        headers,
        start_time="2030-01-07T10:00:00-03:00",
        end_time="2030-01-07T11:00:00-03:00",
    )

    response = await client.get(
        f"/businesses/{business['id']}/availability",
        params={
            "service_id": service["id"],
            "day": "2030-01-07",
            "professional_id": professional["id"],
        },
    )

    assert response.status_code == 200
    assert response.json()[0]["professional_id"] == professional["id"]

    slots = response.json()[0]["slots"]
    assert "2030-01-07T10:00:00-03:00" not in slots
    assert len(slots) == 6


async def test_get_availability_professional_without_working_hours(
    client,
    auth_headers,
    create_business,
    create_service,
    create_professional,
    create_professional_service,
    create_working_hour,
):
    headers = await auth_headers()
    business = await create_business(headers)
    service = await create_service(business["id"], headers)
    professional = await create_professional(business["id"], headers)
    await create_professional_service(
        business_id=business["id"],
        professional_id=professional["id"],
        service_id=service["id"],
        headers=headers,
    )
    await create_working_hour(
        business["id"],
        professional["id"],
        headers,
        weekday=3,
        start_time="09:00",
        end_time="12:00",
    )

    response = await client.get(
        f"/businesses/{business['id']}/availability",
        params={"service_id": service["id"], "day": "2030-01-07"},
    )

    assert response.status_code == 200
    slots = response.json()[0]["slots"]
    assert len(slots) == 0


async def test_get_availability_service_from_another_business(
    client,
    auth_headers,
    create_business,
    create_service,
):
    headers = await auth_headers()
    business1 = await create_business(headers)
    business2 = await create_business(headers, "Test")
    await create_service(business1["id"], headers)
    service2 = await create_service(business2["id"], headers)

    response = await client.get(
        f"/businesses/{business1['id']}/availability",
        params={"service_id": service2["id"], "day": "2030-01-07"},
    )

    assert response.status_code == 404
