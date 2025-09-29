# db.py
import asyncpg
from datetime import date

DB_USER = "root"
DB_PASSWORD = "luravi"
DB_NAME = "mydb"
DB_HOST = "localhost"
DB_PORT = 5432

pool: asyncpg.Pool | None = None

async def create_pool():
    global pool
    if pool is None:
        pool = await asyncpg.create_pool(
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            host=DB_HOST,
            port=DB_PORT
        )

async def add_task(user_id: int, task_text: str, task_date: date):
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO notes (user_id, task, task_date) VALUES ($1, $2, $3)",
            user_id, task_text, task_date
        )

async def get_tasks(user_id: int, task_date: date):
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, task FROM notes WHERE user_id=$1 AND task_date=$2 ORDER BY id",
            user_id, task_date
        )
        return rows

async def delete_task(user_id: int, task_id: int):
    async with pool.acquire() as conn:
        await conn.execute(
            "DELETE FROM notes WHERE user_id=$1 AND id=$2",
            user_id, task_id
        )

async def delete_all_tasks(user_id: int, task_date: date):
    async with pool.acquire() as conn:
        await conn.execute(
            "DELETE FROM notes WHERE user_id=$1 AND task_date=$2",
            user_id, task_date
        )
