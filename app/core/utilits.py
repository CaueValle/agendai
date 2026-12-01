from slugify import slugify
from sqlalchemy import select

from app.core.deps import SessionDep
from app.models import Business


async def generate_unique_slug(session: SessionDep, name: str) -> str:
    base = slugify(name)[:90] or "negocio"
    slug = base
    n = 2
    while await session.scalar(select(Business.id).where(Business.slug == slug)):
        slug = f"{base}-{n}"
        n += 1
    return slug
