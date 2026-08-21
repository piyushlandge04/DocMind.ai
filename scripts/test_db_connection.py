import asyncio
import os
import sys

# Ensure root directory is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config.settings import settings
from app.db.database import check_database_connection, close_db_connection, engine
from app.db.session import get_db_context


async def main() -> None:
    print("=" * 60)
    print("Testing PostgreSQL Database Connection")
    print("=" * 60)
    print(f"Database Name : {settings.POSTGRES_DB}")
    print(f"Database Host : {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}")
    print(f"Database User : {settings.POSTGRES_USER}")
    print(f"Database URL  : {settings.DATABASE_URL.split('@')[-1]}")
    print(f"Connection Pool: Size={settings.DB_POOL_SIZE}, Max Overflow={settings.DB_MAX_OVERFLOW}")
    print("-" * 60)

    # 1. Test raw connectivity
    print("1. Pinging Database Engine...")
    result = await check_database_connection()
    print(f"Engine Ping Result: {result}")

    if result["status"] == "connected":
        print(" Successfully established connection with PostgreSQL engine!")
        print(f"   PostgreSQL Version: {result.get('version')}")
    else:
        print(f" Connection to PostgreSQL failed: {result.get('error')}")

    # 2. Test session factory & transaction context
    print("-" * 60)
    print("2. Testing Transaction Session Context (get_db_context)...")
    try:
        async with get_db_context() as session:
            from sqlalchemy import text
            res = await session.execute(text("SELECT 1 AS alive, current_database() AS db_name;"))
            row = res.mappings().one()
            print(f" Session query succeeded! Active DB: {row['db_name']}, Alive: {row['alive']}")
    except Exception as e:
        print(f" Session query failed: {e}")

    # 3. Clean disposal
    print("-" * 60)
    await close_db_connection()
    print("Pool disposed cleanly.")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
