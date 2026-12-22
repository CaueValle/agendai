from datetime import datetime
from zoneinfo import ZoneInfo


async def test_create_appointment(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
    create_working_hour,
):
    owner = await auth_headers()
    user = await auth_headers("user@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    service = await create_service(business["id"], owner)
    await create_working_hour(business["id"], professional["id"], owner)
    await create_professional_service(
        business["id"], professional["id"], service["id"], owner
    )

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": service["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=user,
    )

    assert response.status_code == 201
    data = response.json()
    assert datetime.fromisoformat(data["end_time"]) == datetime(
        2030, 1, 7, 11, 0, tzinfo=ZoneInfo(business["timezone"])
    )
    assert data["price_amount"] == "40.00"
    assert data["status"] == "scheduled"
    assert data["professional_id"] == professional["id"]


async def test_create_appointment_unauthenticated(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
    create_working_hour,
):
    owner = await auth_headers()
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    service = await create_service(business["id"], owner)
    await create_working_hour(business["id"], professional["id"], owner)
    await create_professional_service(
        business["id"], professional["id"], service["id"], owner
    )

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": service["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
    )

    assert response.status_code == 401


async def test_create_appointment_in_a_time_off(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
    create_working_hour,
    create_time_off,
):
    owner = await auth_headers()
    user = await auth_headers("user@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    service = await create_service(business["id"], owner)
    await create_working_hour(business["id"], professional["id"], owner)
    await create_professional_service(
        business["id"], professional["id"], service["id"], owner
    )
    await create_time_off(
        business["id"],
        professional["id"],
        owner,
        start_time="2030-01-07T08:00:00-03:00",
        end_time="2030-01-07T18:00:00-03:00",
    )

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": service["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=user,
    )

    assert response.status_code == 409


async def test_create_appointment_after_working_hour(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
    create_working_hour,
):
    owner = await auth_headers()
    user = await auth_headers("user@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    service = await create_service(business["id"], owner)
    await create_working_hour(business["id"], professional["id"], owner)
    await create_professional_service(
        business["id"], professional["id"], service["id"], owner
    )

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": service["id"],
            "start_time": "2030-01-07T13:00:00-03:00",
        },
        headers=user,
    )

    assert response.status_code == 409


async def test_create_two_appointments_in_the_same_hour(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
    create_working_hour,
):
    owner = await auth_headers()
    user1 = await auth_headers("user1@example.com")
    user2 = await auth_headers("user2@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    service = await create_service(business["id"], owner)
    await create_working_hour(business["id"], professional["id"], owner)
    await create_professional_service(
        business["id"], professional["id"], service["id"], owner
    )

    response_create = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": service["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=user1,
    )

    assert response_create.status_code == 201

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": service["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=user2,
    )

    assert response.status_code == 409


async def test_create_appointment_after_cancellation(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
    create_working_hour,
):
    owner = await auth_headers()
    user1 = await auth_headers("user1@example.com")
    user2 = await auth_headers("user2@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    service = await create_service(business["id"], owner)
    await create_working_hour(business["id"], professional["id"], owner)
    await create_professional_service(
        business["id"], professional["id"], service["id"], owner
    )

    response_appointment = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": service["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=user1,
    )

    assert response_appointment.status_code == 201

    appointment = response_appointment.json()

    response_cancel = await client.post(
        f"/businesses/{business['id']}/appointments/{appointment['id']}/cancel",
        headers=user1,
    )

    assert response_cancel.status_code == 200

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": service["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=user2,
    )

    assert response.status_code == 201


async def test_create_appointment_with_an_inactive_professional(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
    create_working_hour,
):
    owner = await auth_headers()
    user = await auth_headers("user@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    service = await create_service(business["id"], owner)
    await create_working_hour(business["id"], professional["id"], owner)
    await create_professional_service(
        business["id"], professional["id"], service["id"], owner
    )

    response_update = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}",
        json={"is_active": False},
        headers=owner,
    )

    assert response_update.status_code == 200

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": service["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=user,
    )

    assert response.status_code == 404


async def test_create_appointment_professional_doesnt_offer_the_service(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_working_hour,
):
    owner = await auth_headers()
    user = await auth_headers("user@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    service = await create_service(business["id"], owner)
    await create_working_hour(business["id"], professional["id"], owner)

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": service["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=user,
    )

    assert response.status_code == 404


async def test_create_appointment_without_time_zone(
    client,
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_professional_service,
    create_working_hour,
):
    owner = await auth_headers()
    user = await auth_headers("user@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    service = await create_service(business["id"], owner)
    await create_working_hour(business["id"], professional["id"], owner)
    await create_professional_service(
        business["id"], professional["id"], service["id"], owner
    )

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": service["id"],
            "start_time": "2030-01-07T10:30:00",
        },
        headers=user,
    )

    assert response.status_code == 422
