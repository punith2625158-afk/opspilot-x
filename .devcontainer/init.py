"""Initialize private demo credentials without printing or overwriting them."""
import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parent.parent
target = root / ".env"
keys = ("MYSQL_PASSWORD", "MYSQL_ROOT_PASSWORD", "OPS_TOKEN",
        "OPS_ANALYZER_TOKEN", "OPS_JWT_SECRET", "OPS_AUDIT_KEY")
try:
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
except FileExistsError:
    print("Existing .env preserved. Ensure it contains all required demo credentials.")
else:
    with os.fdopen(fd, "w") as handle:
        for key in keys:
            handle.write(f"{key}={secrets.token_hex(32)}\n")
    print("Private demo credentials initialized.")
