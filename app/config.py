from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    secret_key: str = "change-this-secret-key-in-production"
    database_url: str = "sqlite:///./data/tasks.db"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
