import json
from pathlib import Path

import pytest

from src.match_validator import validate_match


DATA_FILE = (
    Path(__file__).parent.parent
    / "test_data"
    / "invalid_matches.json"
)


def load_invalid_matches():
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


@pytest.mark.parametrize(
    "match",
    load_invalid_matches(),
    ids=lambda match: match["match_id"],
)
def test_invalid_match_detected(match):
    errors = validate_match(match)

    assert match["expected_error"] in errors, (
        f"Expected error '{match['expected_error']}' "
        f"was not found for match {match['match_id']}. "
        f"Actual errors: {errors}"
    )