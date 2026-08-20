import pytest

from src.match_validator import is_valid_transition


@pytest.mark.parametrize(
    "current_status,new_status",
    [
        ("Scheduled", "Scheduled"),
        ("Scheduled", "Live"),
        ("Live", "Live"),
        ("Live", "Completed"),
        ("Completed", "Completed"),
    ],
)
def test_valid_status_transitions(current_status, new_status):
    assert is_valid_transition(current_status, new_status) is True


@pytest.mark.parametrize(
    "current_status,new_status",
    [
        ("Scheduled", "Completed"),
        ("Completed", "Scheduled"),
        ("Completed", "Live"),
        ("Live", "Scheduled"),
    ],
)
def test_invalid_status_transitions(current_status, new_status):
    assert is_valid_transition(current_status, new_status) is False


def test_completed_match_cannot_return_to_scheduled():
    assert is_valid_transition("Completed", "Scheduled") is False


def test_completed_match_cannot_return_to_live():
    assert is_valid_transition("Completed", "Live") is False


def test_scheduled_match_cannot_directly_complete():
    assert is_valid_transition("Scheduled", "Completed") is False


def test_live_match_can_be_completed():
    assert is_valid_transition("Live", "Completed") is True


def test_unknown_current_status_is_invalid():
    assert is_valid_transition("Unknown", "Live") is False


def test_unknown_new_status_is_invalid():
    assert is_valid_transition("Live", "Unknown") is False