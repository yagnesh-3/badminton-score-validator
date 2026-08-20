import json
from pathlib import Path

from src.match_validator import validate_match


DATA_FILE = Path(__file__).parent.parent / "test_data" / "matches.json"


def load_test_data():
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def test_valid_matches():
    data = load_test_data()

    for match in data["valid_matches"]:
        errors = validate_match(match)

        assert errors == [], (
            f"Valid match {match['match_id']} failed validation: {errors}"
        )


def test_invalid_matches():
    data = load_test_data()

    for match in data["invalid_matches"]:
        errors = validate_match(match)

        assert errors, (
            f"Invalid match {match['match_id']} unexpectedly passed validation"
        )