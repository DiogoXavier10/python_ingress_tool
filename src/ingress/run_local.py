from __future__ import annotations

import json
from pathlib import Path

from ingress import lambda_handler  # <-- adjust import to where this file lives

# Load config
config = json.loads(Path("config_footprint.json").read_text())

# Call the Lambda handler locally
result = lambda_handler.handler({"config": config}, context=None)

print(result)