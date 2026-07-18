"""
View and authenticate users directly against the Postgres `users` table.

Usage (run inside the backend container or venv, from the backend/ directory):

  # List all users
  python scripts/view_users.py list

  # Check a login (email + password) against the hashed_password in the DB
  python scripts/view_users.py check-login user@example.com "MyPassword123"

  # Show one user's full row by email
  python scripts/view_users.py show user@example.com
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.security import verify_password  # noqa: E402
from app.db.session import AsyncSessionLocal  # noqa: E402
from app.repositories.user_repository import UserRepository  # noqa: E402


async def list_users() -> None:
    async with AsyncSessionLocal() as db:
        from sqlalchemy import select
        from app.models.user import User

        result = await db.execute(select(User).order_by(User.created_at))
        users = result.scalars().all()

        if not users:
            print("No users found in the database.")
            return

        print(f"{'ID':<38} {'EMAIL':<30} {'ROLE':<8} {'ACTIVE':<7} CREATED_AT")
        print("-" * 110)
        for u in users:
            print(f"{str(u.id):<38} {u.email:<30} {u.role.value:<8} {str(u.is_active):<7} {u.created_at}")


async def show_user(email: str) -> None:
    async with AsyncSessionLocal() as db:
        repo = UserRepository(db)
        user = await repo.get_by_email(email)
        if not user:
            print(f"No user found with email: {email}")
            return
        print("id:               ", user.id)
        print("email:            ", user.email)
        print("full_name:        ", user.full_name)
        print("role:             ", user.role.value)
        print("is_active:        ", user.is_active)
        print("hashed_password:  ", user.hashed_password)
        print("created_at:       ", user.created_at)
        print("updated_at:       ", user.updated_at)


async def check_login(email: str, password: str) -> None:
    async with AsyncSessionLocal() as db:
        repo = UserRepository(db)
        user = await repo.get_by_email(email)
        if not user:
            print(f"AUTH FAILED — no user with email: {email}")
            return

        if verify_password(password, user.hashed_password):
            print(f"AUTH SUCCESS — password matches for {email} (role: {user.role.value}, active: {user.is_active})")
        else:
            print(f"AUTH FAILED — incorrect password for {email}")


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        return

    command = sys.argv[1]

    if command == "list":
        asyncio.run(list_users())
    elif command == "show" and len(sys.argv) == 3:
        asyncio.run(show_user(sys.argv[2]))
    elif command == "check-login" and len(sys.argv) == 4:
        asyncio.run(check_login(sys.argv[2], sys.argv[3]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
