from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete

from app.domains.users.model import User


class UserNotFound(Exception):
    pass


async def delete_user(db: AsyncSession, *, user_id: int) -> None:
    async with db.begin():
        result = await db.execute(
            delete(User).where(User.id == user_id)
        )
        if result.rowcount == 0:
            raise UserNotFound()
