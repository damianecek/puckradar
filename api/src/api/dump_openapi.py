"""Write the API's OpenAPI schema to api/openapi.json; the web app generates its types from it."""

import json
from pathlib import Path

from api.main import app

OUT = Path(__file__).resolve().parents[2] / "openapi.json"

if __name__ == "__main__":
    OUT.write_text(json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n")
    print(f"wrote {OUT}")
