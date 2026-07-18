"""
Seed script: creates a demo admin user and a demo regular user.
Run with: python seed.py (from the backend/ directory, inside the container or venv)
"""
import asyncio

from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        repo = UserRepository(db)

        admin = await repo.get_by_email("admin@example.com")
        if not admin:
            admin = User(
                email="admin@example.com",
                full_name="Admin User",
                hashed_password=hash_password("Admin@123"),
                role=UserRole.ADMIN,
            )
            await repo.create(admin)
            print("Created admin user: admin@example.com / Admin@123")
        else:
            print("Admin user already exists, skipping.")

        demo = await repo.get_by_email("demo@example.com")
        if not demo:
            demo = User(
                email="demo@example.com",
                full_name="Demo User",
                hashed_password=hash_password("Demo@1234"),
                role=UserRole.USER,
            )
            await repo.create(demo)
            print("Created demo user: demo@example.com / Demo@1234")
        else:
            print("Demo user already exists, skipping.")


if __name__ == "__main__":
    asyncio.run(seed())
