import json
from pathlib import Path
from typing import Any

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def score() -> dict[str, Any]:
    """Real /v1/score/2026-12-14 response: 5 games, ids 2026020531-35, all OFF."""
    data: dict[str, Any] = json.loads((FIXTURES / "score_2026-12-14.json").read_text())
    return data
