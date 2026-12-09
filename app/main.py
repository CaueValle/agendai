from fastapi import FastAPI

from app.routers.auth import router as auth_router
from app.routers.business import router as business_router
from app.routers.professionals import router as professional_router
from app.routers.services import router as service_router

app = FastAPI()

app.include_router(auth_router)
app.include_router(business_router)
app.include_router(service_router)
app.include_router(professional_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
