import asyncio
from datetime import time
from decimal import Decimal

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models import (
    Business,
    Membership,
    Professional,
    ProfessionalService,
    Service,
    User,
    WorkingHours,
)
from app.schemas import Role

OWNER_EMAIL = "dono@agendai.com"
OWNER_PASSWORD = "senha12345"


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        if await db.scalar(select(User.id).where(User.email == OWNER_EMAIL)):
            print("Seed já foi executado. Nada a fazer.")
            return

        owner = User(
            name="Zé da Barbearia",
            email=OWNER_EMAIL,
            hashed_password=hash_password(OWNER_PASSWORD),
        )

        db.add(owner)
        await db.flush()

        business = Business(
            name="Barbearia Slim",
            slug="barbearia-slim",
            timezone="America/Sao_Paulo",
            owner_id=owner.id,
        )

        db.add(business)
        await db.flush()

        db.add(Membership(user_id=owner.id, business_id=business.id, role=Role.OWNER))

        corte = Service(
            name="Corte",
            duration_minutes=40,
            price_amount=Decimal("50.00"),
            business_id=business.id,
        )

        barba = Service(
            name="Barba",
            duration_minutes=20,
            price_amount=Decimal("30.00"),
            business_id=business.id,
        )

        combo = Service(
            name="Combo",
            duration_minutes=60,
            price_amount=Decimal("70.00"),
            business_id=business.id,
        )

        db.add_all([corte, barba, combo])
        await db.flush()

        josias = Professional(
            name="Josias", bio="Especialista em cortes sociais", business_id=business.id
        )

        monica = Professional(
            name="Mônica",
            bio="Especialista em coloração capilar",
            business_id=business.id,
        )

        ralph = Professional(
            name="Ralph", bio="Especialista em visagismo", business_id=business.id
        )

        db.add_all([josias, monica, ralph])
        await db.flush()

        professionals = [josias, monica, ralph]

        for professional in professionals:
            db.add(
                WorkingHours(
                    professional_id=professional.id,
                    weekday=5,
                    start_time=time(9, 0),
                    end_time=time(15, 0),
                )
            )
            for weekday in range(5):
                db.add(
                    WorkingHours(
                        professional_id=professional.id,
                        weekday=weekday,
                        start_time=time(9, 0),
                        end_time=time(12, 0),
                    )
                )
                db.add(
                    WorkingHours(
                        professional_id=professional.id,
                        weekday=weekday,
                        start_time=time(13, 0),
                        end_time=time(18, 0),
                    )
                )

        services = [corte, barba, combo]

        for professional in professionals:
            for service in services:
                db.add(
                    ProfessionalService(
                        professional_id=professional.id, service_id=service.id
                    )
                )

        await db.commit()
        print(f"Seed concluído! Login: {OWNER_EMAIL} / {OWNER_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(seed())
