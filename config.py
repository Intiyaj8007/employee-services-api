import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME")

if not SECRET_KEY:
    raise ValueError("SECRET_KEY is missing from .env")

if not ADMIN_USERNAME:
    raise ValueError("ADMIN_USERNAME is missing from .env")