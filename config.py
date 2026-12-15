from pathlib import Path

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class TrainerAccount(BaseModel):
    email: str
    password: str
    first_name: str
    last_name: str


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    # Paths
    FRONT_DIRECTORY: Path = Path("public/")

    # Database
    DATABASE_URL: str = "sqlite:///./test.db"

    # Auth
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days by default
    JWT_ALGORITHM: str = "HS256"
    JWT_SECRET_KEY: str

    # Initial admin (reception) account, created on startup if both are set
    ADMIN_EMAIL: str | None = None
    ADMIN_PASSWORD: str | None = None

    # Trainer accounts created on startup (SFV-5, Z7), as a JSON list, e.g.
    # TRAINERS='[{"email": "anna@studio.pl", "password": "...",
    #             "first_name": "Anna", "last_name": "Nowak"}]'
    TRAINERS: list[TrainerAccount] = []

    # Timezone used to decide what "today" is for pass validity
    TIMEZONE: str = "Europe/Warsaw"


settings = Settings()
