"""
Pomodoro helpers for checklist normalization and session scoring.
"""

from math import ceil


def normalize_checklist(raw_items: list[dict] | list[str], max_items: int = 5) -> list[dict]:
    """Return up to max_items normalized checklist entries."""
    normalized: list[dict] = []

    for item in raw_items[:max_items]:
        if isinstance(item, str):
            title = item.strip()
            done = False
        else:
            title = str(item.get("title", "")).strip()
            done = bool(item.get("done", False))

        if title:
            normalized.append({"title": title, "done": done})

    return normalized


def build_pomodoro_result(checklist: list[dict]) -> dict:
    """Build a deterministic score, emoji, and message from checklist completion."""
    total_items = len(checklist)
    completed_items = sum(1 for item in checklist if item.get("done"))

    if total_items == 0:
        return {
            "completed_items": 0,
            "total_items": 0,
            "rating_score": 0,
            "rating_emoji": "🫥",
            "rating_headline": "No focus plan recorded",
            "feedback_message": "Add at least one focus item before starting a session.",
        }

    completion_ratio = completed_items / total_items

    if completed_items == total_items:
        headline = "You did very well"
        message = f"You completed all {total_items} checklist items and closed the session strongly."
        emoji = "😄"
        score = 5
    elif completed_items >= max(total_items - 1, ceil(total_items * 0.8)):
        headline = "Very strong session"
        message = "You cleared nearly everything. One small item is left for the next pass."
        emoji = "👏"
        score = 4
    elif completion_ratio >= 0.5:
        headline = "Good progress"
        message = "You moved the work forward. Tighten the next session around the remaining items."
        emoji = "🙂"
        score = 3
    elif completed_items >= 1:
        headline = "This session needed a tighter scope"
        message = (
            f"You finished {completed_items} of {total_items} checklist items. "
            "Make the next session smaller and more specific."
        )
        emoji = "😕"
        score = 2
    else:
        headline = "This session slipped"
        message = "You did not finish any checklist items. Reset the scope and start a shorter, clearer pass."
        emoji = "😶"
        score = 1

    return {
        "completed_items": completed_items,
        "total_items": total_items,
        "rating_score": score,
        "rating_emoji": emoji,
        "rating_headline": headline,
        "feedback_message": message,
    }
