"""Mint short-lived tokens for local sandbox development and synthetic CI only."""
import argparse
import base64
import hashlib
import hmac
import json
import os
import time


def encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def mint(role: str, *, subject: str | None = None, issuer: str | None = None,
         audience: str | None = None, issued: int | None = None, lifetime: int = 600) -> str:
    secret = os.environ.get("OPS_JWT_SECRET", "").encode()
    if len(secret) < 32:
        raise ValueError("Set OPS_JWT_SECRET to a random local sandbox value of at least 32 bytes")
    now = int(time.time()) if issued is None else issued
    header = {"alg": "HS256", "typ": "JWT"}
    claims = {
        "sub": subject or ("sandbox-" + role),
        "iss": issuer or os.getenv("OPS_JWT_ISSUER", "https://opspilot.local"),
        "aud": [audience or os.getenv("OPS_JWT_AUDIENCE", "opspilot-gateway")],
        "iat": now, "exp": now + lifetime, "roles": [role],
    }
    msg = ".".join(encode(json.dumps(part, separators=(",", ":")).encode()) for part in (header, claims))
    return f"{msg}.{encode(hmac.digest(secret, msg.encode(), hashlib.sha256))}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("viewer", "operator", "admin"))
    args = parser.parse_args()
    print(mint(args.role))
