def validate_score(score):
    """
    Validate the current match score.

    Expected format:
        {
            "player1": 21,
            "player2": 18
        }

    Returns:
        list[str]: List of validation errors.
    """

    errors = []

    if not score:
        return ["Score is missing"]

    if "player1" not in score or "player2" not in score:
        return ["Score must contain Player 1 and Player 2 scores"]

    player1_score = score["player1"]
    player2_score = score["player2"]

    # Scores must be integers
    if not isinstance(player1_score, int) or not isinstance(player2_score, int):
        return ["Scores must be integers"]

    # Negative scores are invalid
    if player1_score < 0 or player2_score < 0:
        errors.append("Score cannot be negative")

    return errors


def validate_completed_game(score):
    """
    Validate whether a badminton game has a valid final score.

    Standard badminton rules:
    - A game is normally won at 21 points.
    - A player must win by 2 points.
    - At 30 points, the player reaching 30 wins.
    """

    errors = validate_score(score)

    if errors:
        return errors

    player1 = score["player1"]
    player2 = score["player2"]

    # At least one player must reach 21
    if max(player1, player2) < 21:
        errors.append("Completed game must have at least 21 points")

    # 30 is the maximum possible score
    if player1 > 30 or player2 > 30:
        errors.append("A badminton game cannot exceed 30 points")

    # Determine winner
    winner = max(player1, player2)
    loser = min(player1, player2)

    if player1 == player2:
        errors.append("Completed game cannot have a tied score at 21 or above")
    elif winner < 30 and loser >= 20:
        if winner - loser != 2:
            errors.append(
                "Winner must have a 2-point advantage unless the score reaches 30"
            )

    return errors