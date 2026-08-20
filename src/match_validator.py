VALID_STATUSES = {"Scheduled", "Live", "Completed"}

from src.score_validator import validate_completed_game, validate_score

ALLOWED_TRANSITIONS = {
    "Scheduled": {"Scheduled", "Live"},
    "Live": {"Live", "Completed"},
    "Completed": {"Completed"},
}


def validate_match(match):
    """
    Validate basic match information and business rules.

    Returns:
        list[str]: List of validation errors.
    """

    errors = []

    if not isinstance(match, dict):
        return ["Match must be an object"]

    # Match ID validation
    if not match.get("match_id"):
        errors.append("Missing match ID")

    # Player / Team validation
    if not match.get("player1"):
        errors.append("Missing Player 1 / Team 1 information")

    if not match.get("player2"):
        errors.append("Missing Player 2 / Team 2 information")

    if match.get("player1") == match.get("player2") and match.get("player1"):
        errors.append("Player 1 / Team 1 and Player 2 / Team 2 cannot be the same")

    # Status validation
    status = match.get("status")

    if status not in VALID_STATUSES:
        errors.append(f"Invalid match status: {status}")

    # Completed match validation
    if status == "Completed":
        if not match.get("score"):
            errors.append("Completed match has no score")
        else:
            errors.extend(validate_completed_game(match["score"]))

        if not match.get("games"):
            errors.append("Completed match has no game/set scores")
        elif not isinstance(match["games"], list):
            errors.append("Game/set scores must be a list")
        else:
            for game_number, game_score in enumerate(match["games"], start=1):
                for error in validate_completed_game(game_score):
                    errors.append(f"Game/set {game_number}: {error}")

    elif match.get("score") is not None:
        errors.extend(validate_score(match["score"]))

    return errors


def validate_live_score_update(previous_score, current_score):
    """Validate that a live match has a valid score update."""

    errors = validate_score(current_score)

    if errors:
        return errors

    if previous_score == current_score:
        return ["Live match score has not been updated"]

    return []


def is_valid_transition(current_status, new_status):
    """
    Check whether a match status transition is valid.
    """

    if current_status not in ALLOWED_TRANSITIONS:
        return False

    return new_status in ALLOWED_TRANSITIONS[current_status]