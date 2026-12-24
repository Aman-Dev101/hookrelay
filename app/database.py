import os

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


def clean_url(raw: str) -> str:
    text = "".join(raw.split()).strip("\"'")  # remove spaces, newlines, quotes
    if "://" not in text:
        raise RuntimeError("DATABASE_URL is not a database connection string")
    address = text.split("://", 1)[1].split("?")[0]
    query = "?ssl=require" if "neon.tech" in address else ""
    return f"postgresql+asyncpg://{address}{query}"


load_dotenv()
engine = create_async_engine(
    clean_url(os.environ["DATABASE_URL"]), pool_pre_ping=True
)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)