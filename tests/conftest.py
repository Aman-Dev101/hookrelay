import os

os.environ["API_KEY"] = "test-key"
os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5440/hookrelay"
)