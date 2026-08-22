from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    db_server: str = "localhost,1433"
    db_name: str = "DraftApp"
    db_user: str = "sa"
    db_password: str = "YourStrong@Passw0rd"
    db_driver: str = "ODBC Driver 18 for SQL Server"

    backfill_seasons: str = "2023,2024,2025,2026"
    enable_scheduler: bool = True

    @property
    def seasons(self) -> list[int]:
        return [int(s.strip()) for s in self.backfill_seasons.split(",") if s.strip()]

    @property
    def sqlalchemy_url(self) -> str:
        # mssql+pyodbc connection string built from the pieces above.
        # BUG FIX: db_password is URL-encoded via quote_plus — the default
        # password contains an "@" character, which without encoding gets
        # misread as "end of credentials, start of host" a character early,
        # corrupting the server name entirely.
        user = quote_plus(self.db_user)
        password = quote_plus(self.db_password)
        driver = quote_plus(self.db_driver)
        return (
            f"mssql+pyodbc://{user}:{password}"
            f"@{self.db_server}/{self.db_name}"
            f"?driver={driver}"
            f"&TrustServerCertificate=yes"
        )


settings = Settings()
