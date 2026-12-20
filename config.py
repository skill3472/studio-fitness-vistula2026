from decimal import Decimal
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

    # Price of one extra entry bought at the reception when a quantity pass runs
    # out (PO decision sfv-7), in PLN. Unset: the price is not shown anywhere.
    EXTRA_ENTRY_PRICE: Decimal | None = None

    # E-mail through the Resend API (PO decisions sfv-16, sfv-23). Without the key
    # messages are only written to the log, which is enough for local development.
    # MAIL_FROM must use a domain verified in Resend.
    RESEND_API_KEY: str | None = None
    MAIL_FROM: str = "Studio Fitness Vistula <no-reply@localhost>"

    # Password reset codes sent by e-mail (sfv-23)
    PASSWORD_RESET_CODE_MINUTES: int = 15
    PASSWORD_RESET_MAX_ATTEMPTS: int = 5


settings = Settings()
