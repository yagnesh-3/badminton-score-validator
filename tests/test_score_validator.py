import pytest

from src.score_validator import validate_score, validate_completed_game


# -------------------------
# Current score validation
# -------------------------

def test_valid_current_score():
    score = {
        "player1": 15,
        "player2": 12
    }

    errors = validate_score(score)

    assert errors == []


def test_missing_score():
    errors = validate_score(None)

    assert "Score is missing" in errors


def test_missing_player1_score():
    score = {
        "player2": 12
    }

    errors = validate_score(score)

    assert "Score must contain Player 1 and Player 2 scores" in errors


def test_missing_player2_score():
    score = {
        "player1": 15
    }

    errors = validate_score(score)

    assert "Score must contain Player 1 and Player 2 scores" in errors


def test_non_integer_score():
    score = {
        "player1": "21",
        "player2": 18
    }

    errors = validate_score(score)

    assert "Scores must be integers" in errors


def test_negative_score():
    score = {
        "player1": -1,
        "player2": 10
    }

    errors = validate_score(score)

    assert "Score cannot be negative" in errors


# -------------------------
# Completed game validation
# -------------------------

@pytest.mark.parametrize(
    "player1, player2",
    [
        (21, 18),
        (21, 19),
        (22, 20),
        (25, 23),
        (30, 29),
    ]
)
def test_valid_completed_scores(player1, player2):
    score = {
        "player1": player1,
        "player2": player2
    }

    errors = validate_completed_game(score)

    assert errors == []


@pytest.mark.parametrize(
    "player1, player2",
    [
        (21, 20),
        (25, 24),
        (29, 28),
    ]
)
def test_invalid_completed_scores_without_required_margin(player1, player2):
    score = {
        "player1": player1,
        "player2": player2
    }

    errors = validate_completed_game(score)

    assert (
        "Winner must have a 2-point advantage unless the score reaches 30"
        in errors
    )


def test_score_above_30_is_invalid():
    score = {
        "player1": 31,
        "player2": 20
    }

    errors = validate_completed_game(score)

    assert "A badminton game cannot exceed 30 points" in errors


def test_completed_game_below_21_is_invalid():
    score = {
        "player1": 18,
        "player2": 15
    }

    errors = validate_completed_game(score)

    assert "Completed game must have at least 21 points" in errors


def test_30_30_is_invalid():
    score = {
        "player1": 30,
        "player2": 30
    }

    errors = validate_completed_game(score)

    assert "Completed game cannot have a tied score at 21 or above" in errors