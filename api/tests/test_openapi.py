import json
from pathlib import Path

from api.main import app


def test_openapi_dump_is_current() -> None:
    dumped = json.loads((Path(__file__).parent.parent / "openapi.json").read_text())

    assert dumped == app.openapi(), "run: uv run python -m api.dump_openapi"
