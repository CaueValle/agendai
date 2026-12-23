from fastapi import FastAPI

from app.routers.appointments import me_router
from app.routers.appointments import router as appointments_router
from app.routers.auth import router as auth_router
from app.routers.availability import router as availability_router
from app.routers.businesses import router as business_router
from app.routers.professional_services import router as professional_service_router
from app.routers.professionals import router as professional_router
from app.routers.services import router as service_router
from app.routers.time_off import router as time_off_router
from app.routers.working_hours import router as working_hours_router

app = FastAPI()

app.include_router(appointments_router)
app.include_router(auth_router)
app.include_router(availability_router)
app.include_router(business_router)
app.include_router(me_router)
app.include_router(professional_service_router)
app.include_router(professional_router)
app.include_router(service_router)
app.include_router(time_off_router)
app.include_router(working_hours_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
