import os
from functools import lru_cache
from pydantic import BaseModel, Field


class Settings(BaseModel):
    """Central application configuration loaded from environment variables."""

    app_name: str = Field(default="Sales & Support Bot Backend")
    environment: str = Field(default=os.getenv("ENVIRONMENT", "local"))

    aws_region: str = Field(default=os.getenv("AWS_REGION", "us-east-1"))
    bedrock_model_id: str = Field(default=os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0"))
    bedrock_kb_id: str | None = Field(default=os.getenv("BEDROCK_KB_ID"))

    s3_bucket_name: str = Field(default=os.getenv("S3_BUCKET_NAME", ""))
    opensearch_endpoint: str = Field(default=os.getenv("OPENSEARCH_ENDPOINT", ""))

    crm_api_base_url: str = Field(default=os.getenv("CRM_API_BASE_URL", "https://example-crm.local/api"))
    crm_api_key: str = Field(default=os.getenv("CRM_API_KEY", ""))

    ticket_api_base_url: str = Field(default=os.getenv("TICKET_API_BASE_URL", "https://example-support.local/api"))
    ticket_api_key: str = Field(default=os.getenv("TICKET_API_KEY", ""))

    log_level: str = Field(default=os.getenv("LOG_LEVEL", "INFO"))


@lru_cache()
def get_settings() -> Settings:
    """Return cached settings instance for dependency injection."""

    return Settings()


settings = get_settings()
