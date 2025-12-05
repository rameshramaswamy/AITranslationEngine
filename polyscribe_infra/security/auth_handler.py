import json
import requests
from typing import Optional, Dict
from jose import jwt, JWTError
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from polyscribe_infra.security.config import sec_settings
import logging

logger = logging.getLogger("security")

# Define the Scheme
security_scheme = HTTPBearer()

class AuthHandler:
    def __init__(self):
        self.jwks_url = f"https://{sec_settings.AUTH0_DOMAIN}/.well-known/jwks.json"
        self._jwks_cache: Optional[Dict] = None

    def _get_jwks(self):
        """Fetches JSON Web Keys from Identity Provider (with simple caching)."""
        if self._jwks_cache:
            return self._jwks_cache
        
        try:
            response = requests.get(self.jwks_url, timeout=5)
            response.raise_for_status()
            self._jwks_cache = response.json()
            return self._jwks_cache
        except Exception as e:
            logger.error(f"Failed to fetch JWKS: {e}")
            raise HTTPException(status_code=500, detail="Auth Provider Unavailable")

    def verify_token(self, token: str) -> dict:
        """Decodes and validates the JWT."""
        
        # --- MODE 1: LOCAL DEV (Shared Secret) ---
        if sec_settings.AUTH_MODE == "local":
            try:
                payload = jwt.decode(
                    token, 
                    sec_settings.JWT_SECRET_KEY, 
                    algorithms=[sec_settings.JWT_ALGORITHM]
                )
                return payload
            except JWTError:
                raise HTTPException(status_code=401, detail="Invalid Development Token")

        # --- MODE 2: ENTERPRISE (RS256 / JWKS) ---
        jwks = self._get_jwks()
        try:
            # Extract header to find which key signed this token
            unverified_header = jwt.get_unverified_header(token)
        except JWTError:
            raise HTTPException(status_code=401, detail="Invalid Token Header")

        rsa_key = {}
        for key in jwks["keys"]:
            if key["kid"] == unverified_header["kid"]:
                rsa_key = {
                    "kty": key["kty"],
                    "kid": key["kid"],
                    "use": key["use"],
                    "n": key["n"],
                    "e": key["e"]
                }
                break
        
        if not rsa_key:
            raise HTTPException(status_code=401, detail="Token Signing Key Not Found")

        try:
            payload = jwt.decode(
                token,
                rsa_key,
                algorithms=["RS256"],
                audience=sec_settings.AUTH0_AUDIENCE,
                issuer=sec_settings.AUTH0_ISSUER
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token Expired")
        except jwt.JWTClaimsError:
            raise HTTPException(status_code=401, detail="Invalid Claims (Audience/Issuer)")
        except Exception as e:
            raise HTTPException(status_code=401, detail="Could not validate credentials")

# Singleton
auth_handler = AuthHandler()

# Dependency for FastAPI
async def get_current_user(creds: HTTPAuthorizationCredentials = Depends(security_scheme)):
    """
    FastAPI Dependency that extracts the Bearer token and validates it.
    Returns the User Payload (sub, email, roles).
    """
    token = creds.credentials
    payload = auth_handler.verify_token(token)
    
    # Normalize: Map 'sub' (Subject ID) to our internal user_id logic if needed
    return {
        "external_id": payload.get("sub"),
        "email": payload.get("email"),
        "roles": payload.get("https://polyscribe.com/roles", [])
    }