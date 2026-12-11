"""Print a short-lived demo JWT locally for the signed-in Codespaces owner."""
import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "scripts"))
from auth_tokens import mint

for line in (root / ".env").read_text().splitlines():
    if line.startswith("OPS_JWT_SECRET="):
        os.environ["OPS_JWT_SECRET"] = line.partition("=")[2].strip()
        break
print(mint("operator"))
