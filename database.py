import os
import asyncpg
from dotenv import load_dotenv
from contextlib import asynccontextmanager

load_dotenv()

DATABASEGOSHEN_URL = os.getenv("DATABASEGOSHEN_URL")
if not DATABASEGOSHEN_URL:
    raise RuntimeError("DATABASEGOSHEN_URL n'est pas défini dans le fichier .env.")

@asynccontextmanager
async def get_db_connection():
    conn = await asyncpg.connect(DATABASEGOSHEN_URL)
    try:
        yield conn
    finally:
        await conn.close()