from pydantic import BaseSettings

class Settings(BaseSettings):
    secret_key: str
    pepper: str
    db_user: str
    db_password: str
    db_host: str
    db_name: str

    class Config:
        env_file = ".env"

settings = Settings()
