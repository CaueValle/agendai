from datetime import datetime
from zoneinfo import ZoneInfo


async def test_create_appointment(client, structure):
    business = structure["business"]

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=structure["user"],
    )

    assert response.status_code == 201
    data = response.json()
    assert datetime.fromisoformat(data["end_time"]) == datetime(
        2030, 1, 7, 11, 0, tzinfo=ZoneInfo(business["timezone"])
    )
    assert data["price_amount"] == "40.00"
    assert data["status"] == "scheduled"
    assert data["professional_id"] == structure["professional"]["id"]


async def test_create_appointment_unauthenticated(client, structure):
    business = structure["business"]

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
    )

    assert response.status_code == 401


async def test_create_appointment_in_a_time_off(
    client,
    structure,
    create_time_off,
):

    business = structure["business"]
    professional = structure["professional"]

    await create_time_off(
        business["id"],
        professional["id"],
        structure["owner"],
        start_time="2030-01-07T08:00:00-03:00",
        end_time="2030-01-07T18:00:00-03:00",
    )

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=structure["user"],
    )

    assert response.status_code == 409


async def test_create_appointment_after_working_hour(client, structure):
    business = structure["business"]

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T13:00:00-03:00",
        },
        headers=structure["user"],
    )

    assert response.status_code == 409


async def test_create_two_appointments_in_the_same_hour(
    client, structure, auth_headers
):
    business = structure["business"]
    user2 = await auth_headers("user2@example.com")

    response_create = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=structure["user"],
    )

    assert response_create.status_code == 201

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=user2,
    )

    assert response.status_code == 409


async def test_create_appointment_after_cancellation(client, structure, auth_headers):
    business = structure["business"]
    user2 = await auth_headers("user2@example.com")

    response_appointment = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=structure["user"],
    )

    assert response_appointment.status_code == 201

    appointment = response_appointment.json()

    response_cancel = await client.post(
        f"/businesses/{business['id']}/appointments/{appointment['id']}/cancel",
        headers=structure["user"],
    )

    assert response_cancel.status_code == 200

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=user2,
    )

    assert response.status_code == 201


async def test_create_appointment_with_an_inactive_professional(client, structure):
    business = structure["business"]
    professional = structure["professional"]

    response_update = await client.patch(
        f"/businesses/{business['id']}/professionals/{professional['id']}",
        json={"is_active": False},
        headers=structure["owner"],
    )

    assert response_update.status_code == 200

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=structure["user"],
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


async def test_create_appointment_without_time_zone(client, structure):
    business = structure["business"]

    response = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00",
        },
        headers=structure["user"],
    )

    assert response.status_code == 422


async def test_get_appointments_one_user(client, structure, auth_headers):
    business = structure["business"]
    user2 = await auth_headers("user2@example.com")

    response_create_first = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=structure["user"],
    )

    assert response_create_first.status_code == 201

    response_create_second = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T09:30:00-03:00",
        },
        headers=user2,
    )

    assert response_create_second.status_code == 201

    response_get = await client.get("/me/appointments", headers=user2)

    assert response_get.status_code == 200
    data = response_get.json()
    assert len(data) == 1
    assert datetime.fromisoformat(data[0]["start_time"]) == datetime(
        2030, 1, 7, 9, 30, tzinfo=ZoneInfo(business["timezone"])
    )


async def test_get_appointments_not_user_or_owner(client, structure, auth_headers):
    business = structure["business"]
    not_owner = await auth_headers("not_owner@example.com")

    response_create = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=structure["user"],
    )

    assert response_create.status_code == 201

    response_get = await client.get("/me/appointments", headers=not_owner)

    assert response_get.status_code == 200
    data = response_get.json()
    assert len(data) == 0


async def test_get_appointments_from_a_business(
    client,
    structure,
    create_business,
    create_professional,
    create_service,
    create_working_hour,
    create_professional_service,
):
    owner = structure["owner"]
    business1 = structure["business"]
    business2 = await create_business(owner)
    professional = await create_professional(business2["id"], owner)
    service = await create_service(business2["id"], owner)
    await create_working_hour(business2["id"], professional["id"], owner)
    await create_professional_service(
        business2["id"], professional["id"], service["id"], owner
    )

    response_create_first = await client.post(
        f"/businesses/{business1['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T09:30:00-03:00",
        },
        headers=structure["user"],
    )

    assert response_create_first.status_code == 201

    response_create_second = await client.post(
        f"/businesses/{business2['id']}/appointments",
        json={
            "professional_id": professional["id"],
            "service_id": service["id"],
            "start_time": "2030-01-07T11:00:00-03:00",
        },
        headers=structure["user"],
    )

    assert response_create_second.status_code == 201

    response_get = await client.get(
        f"/businesses/{business1['id']}/appointments", headers=owner
    )

    assert response_get.status_code == 200
    data = response_get.json()
    assert len(data) == 1
    assert datetime.fromisoformat(data[0]["start_time"]) == datetime(
        2030, 1, 7, 9, 30, tzinfo=ZoneInfo(business1["timezone"])
    )


async def test_get_appointments_from_business_not_owner(
    client, structure, auth_headers
):
    business = structure["business"]
    not_owner = await auth_headers("not_owner@example.com")

    response_create = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=structure["user"],
    )

    assert response_create.status_code == 201

    response_get = await client.get(
        f"/businesses/{business['id']}/appointments", headers=not_owner
    )

    assert response_get.status_code == 403


async def test_cancel_appointment_owner(client, structure):
    business = structure["business"]

    response_create = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=structure["user"],
    )

    assert response_create.status_code == 201
    appointment_id = response_create.json()["id"]

    response_cancel = await client.post(
        f"/businesses/{business['id']}/appointments/{appointment_id}/cancel",
        headers=structure["owner"],
    )

    assert response_cancel.status_code == 200
    assert response_cancel.json()["status"] == "cancelled"


async def test_cancel_appointment_user(client, structure):
    business = structure["business"]

    response_create = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=structure["user"],
    )

    assert response_create.status_code == 201
    appointment_id = response_create.json()["id"]

    response_cancel = await client.post(
        f"/businesses/{business['id']}/appointments/{appointment_id}/cancel",
        headers=structure["user"],
    )

    assert response_cancel.status_code == 200
    assert response_cancel.json()["status"] == "cancelled"


async def test_cancel_appointment_two_times(client, structure):
    business = structure["business"]

    response_create = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=structure["user"],
    )

    assert response_create.status_code == 201
    appointment_id = response_create.json()["id"]

    response_cancel_first = await client.post(
        f"/businesses/{business['id']}/appointments/{appointment_id}/cancel",
        headers=structure["user"],
    )

    assert response_cancel_first.status_code == 200
    assert response_cancel_first.json()["status"] == "cancelled"

    response_cancel_second = await client.post(
        f"/businesses/{business['id']}/appointments/{appointment_id}/cancel",
        headers=structure["user"],
    )

    assert response_cancel_second.status_code == 409


async def test_cancel_appointment_not_user_or_owner(client, structure, auth_headers):
    business = structure["business"]
    not_owner = await auth_headers("notowner@example.com")

    response_create = await client.post(
        f"/businesses/{business['id']}/appointments",
        json={
            "professional_id": structure["professional"]["id"],
            "service_id": structure["service"]["id"],
            "start_time": "2030-01-07T10:30:00-03:00",
        },
        headers=structure["user"],
    )

    assert response_create.status_code == 201
    appointment_id = response_create.json()["id"]

    response_cancel = await client.post(
        f"/businesses/{business['id']}/appointments/{appointment_id}/cancel",
        headers=not_owner,
    )

    assert response_cancel.status_code == 403
