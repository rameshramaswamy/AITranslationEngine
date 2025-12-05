from pydantic_settings import BaseSettings
from pydantic import Field

class SecuritySettings(BaseSettings):
    # Authentication Mode: "oidc" (Auth0/AWS) or "local" (Dev)
    AUTH_MODE: str = Field(default="local", env="AUTH_MODE")
    
    # For Local Dev (HS256)
    JWT_SECRET_KEY: str = Field(default="dev-secret-key-change-in-prod", env="JWT_SECRET_KEY")
    JWT_ALGORITHM: str = "HS256"
    
    # For Enterprise OIDC (RS256) - Example for Auth0
    AUTH0_DOMAIN: str = Field(default="your-tenant.auth0.com", env="AUTH0_DOMAIN")
    AUTH0_AUDIENCE: str = Field(default="https://api.polyscribe.com", env="AUTH0_AUDIENCE")
    AUTH0_ISSUER: str = Field(default="", env="AUTH0_ISSUER") # Usually https://{domain}/

    class Config:
        env_file = ".env"
        extra = "ignore"

sec_settings = SecuritySettings()