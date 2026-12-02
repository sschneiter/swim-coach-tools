from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""
    extraction_model: str = "claude-opus-4-7"

    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_originals_bucket: str = "originals"
    supabase_highlighted_bucket: str = "highlighted"

    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_monthly: str = ""
    stripe_price_annual: str = ""
    stripe_success_url: str = ""
    stripe_cancel_url: str = ""
    stripe_portal_return_url: str = ""

    plan_cap_programs_per_month: int = 8
    free_cap_programs_per_month: int = 1
    log_level: str = "info"


@lru_cache
def get_settings() -> Settings:
    return Settings()
