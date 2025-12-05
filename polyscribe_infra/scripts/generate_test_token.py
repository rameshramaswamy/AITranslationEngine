import sys
import os
sys.path.append(os.getcwd())

from jose import jwt
from datetime import datetime, timedelta
from polyscribe_infra.security.config import sec_settings

def generate_token():
    secret = sec_settings.JWT_SECRET_KEY
    payload = {
        "sub": "test-user-123",
        "email": "tester@example.com",
        "exp": datetime.utcnow() + timedelta(hours=1),
        "iat": datetime.utcnow()
    }
    token = jwt.encode(payload, secret, algorithm="HS256")
    print("\n--- TEST BEARER TOKEN ---")
    print(token)
    print("-------------------------\n")
    print(f"Curl Command:\ncurl -H \"Authorization: Bearer {token}\" http://localhost:8000/api/v1/jobs/upload-url?filename=test.pdf&file_type=pdf")

if __name__ == "__main__":
    generate_token()