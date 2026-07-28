"""
Application configuration.

Everything here is read from environment variables (see .env.example).
The Groq model names are intentionally configurable rather than hard-coded:
at the time this was written, Groq had already announced the deprecation of
both models named in the assessment brief (llama-3.1-8b-instant and
llama-3.3-70b-versatile) - see the README "A note on the Groq models" section
for details and the swap-in alternatives. Keeping them as env vars means a
model swap is a one-line config change, not a code change.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "AIVOA Customer Complaint Management System"
    ENV: str = "development"

    # Database (mandatory stack: MySQL or PostgreSQL, via SQLAlchemy)
    # e.g. postgresql+psycopg2://user:pass@localhost:5432/complaint_management
    # or   mysql+pymysql://user:pass@localhost:3306/complaint_management
    DATABASE_URL: str = "postgresql+psycopg2://aivoa:aivoa_password@localhost:5432/complaint_management"

    # Groq
    GROQ_API_KEY: str = ""
    # "Fast" model: used for extraction, completeness checks, summaries -
    # short, structured, low-latency calls.
    GROQ_MODEL_FAST: str = "llama-3.1-8b-instant"
    # "Reasoning" model: used for risk classification, root cause and CAPA
    # recommendation - tasks that benefit from a larger model.
    GROQ_MODEL_REASONING: str = "llama-3.3-70b-versatile"
    GROQ_TEMPERATURE: float = 0.2

    # CORS - comma separated list of allowed origins
    CORS_ORIGINS: str = "http://localhost:5173"

    # Completeness gate: below this score, the intake graph stops after the
    # completeness check instead of attempting a risk classification on
    # data that's too thin to classify reliably.
    COMPLETENESS_GATE_THRESHOLD: int = 30

    # How many days back to look for duplicate-candidate complaints
    DUPLICATE_LOOKBACK_DAYS: int = 180

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
