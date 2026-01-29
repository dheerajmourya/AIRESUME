from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./ai_saas.db"

    JWT_SECRET: str = "super-secret-key"
    JWT_ALGO: str = "HS256"
    JWT_EXPIRY: int = 1440  # 24 hrs
    BASE_URL: str = "https://api.jobhuntersa.co.za"

    # --- Resend SMTP EMAIL CONFIG ---
    SMTP_SERVER: str
    SMTP_PORT: int
    SMTP_USERNAME: str
    SMTP_PASSWORD: str
    FROM_EMAIL: str

    class Config:
        env_file = ".env"


settings = Settings()
