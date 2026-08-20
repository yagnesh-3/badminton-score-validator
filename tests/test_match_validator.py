import pytest

from src.match_validator import validate_live_score_update, validate_match


def valid_match():
    return {
        "match_id": "M001",
        "player1": "Player A",
        "player2": "Player B",
        "status": "Live",
        "score": {
            "player1": 15,
            "player2": 12
        },
        "games": [
            {
                "player1": 1,
                "player2": 0
            }
        ]
    }


def test_valid_live_match():
    match = valid_match()

    errors = validate_match(match)

    assert errors == []


def test_missing_match_id():
    match = valid_match()
    match["match_id"] = None

    errors = validate_match(match)

    assert "Missing match ID" in errors


@pytest.mark.parametrize("field", ["player1", "player2"])
def test_missing_player_information(field):
    match = valid_match()
    match[field] = None

    errors = validate_match(match)

    assert any("Missing" in error for error in errors)


def test_same_player_on_both_sides():
    match = valid_match()
    match["player1"] = "Player A"
    match["player2"] = "Player A"

    errors = validate_match(match)

    assert "Player 1 / Team 1 and Player 2 / Team 2 cannot be the same" in errors


def test_invalid_match_status():
    match = valid_match()
    match["status"] = "Playing"

    errors = validate_match(match)

    assert "Invalid match status: Playing" in errors


def test_completed_match_without_score():
    match = valid_match()
    match["status"] = "Completed"
    match["score"] = None

    errors = validate_match(match)

    assert "Completed match has no score" in errors


def test_completed_match_without_game_scores():
    match = valid_match()
    match["status"] = "Completed"
    match["games"] = []

    errors = validate_match(match)

    assert "Completed match has no game/set scores" in errors


def test_completed_match_without_score_and_games():
    match = valid_match()
    match["status"] = "Completed"
    match["score"] = None
    match["games"] = []

    errors = validate_match(match)

    assert "Completed match has no score" in errors
    assert "Completed match has no game/set scores" in errors


def test_completed_match_with_invalid_score_is_rejected():
    match = valid_match()
    match["status"] = "Completed"
    match["score"] = {"player1": 21, "player2": 20}
    match["games"] = [{"player1": 21, "player2": 20}]

    errors = validate_match(match)

    assert any("2-point advantage" in error for error in errors)


def test_completed_match_requires_valid_game_scores():
    match = valid_match()
    match["status"] = "Completed"
    match["score"] = {"player1": 21, "player2": 18}
    match["games"] = [{"player1": 18, "player2": 15}]

    errors = validate_match(match)

    assert "Game/set 1: Completed game must have at least 21 points" in errors


def test_live_match_rejects_unchanged_score():
    score = {"player1": 15, "player2": 12}

    errors = validate_live_score_update(score, score.copy())

    assert errors == ["Live match score has not been updated"]


def test_live_match_accepts_new_valid_score():
    previous_score = {"player1": 15, "player2": 12}
    current_score = {"player1": 16, "player2": 12}

    errors = validate_live_score_update(previous_score, current_score)

    assert errors == []