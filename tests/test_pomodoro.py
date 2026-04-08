from app.utils.pomodoro import build_pomodoro_result, normalize_checklist


def test_normalize_checklist_limits_and_strips():
    raw_items = [
        "  Draft opening pitch  ",
        {"title": "Polish UI animation", "done": True},
        "Record demo clip",
        "Validate Cloud Run health",
        "Tune README copy",
        "This sixth item should be dropped",
    ]

    normalized = normalize_checklist(raw_items)

    assert normalized == [
        {"title": "Draft opening pitch", "done": False},
        {"title": "Polish UI animation", "done": True},
        {"title": "Record demo clip", "done": False},
        {"title": "Validate Cloud Run health", "done": False},
        {"title": "Tune README copy", "done": False},
    ]


def test_build_pomodoro_result_rewards_full_completion():
    checklist = [
        {"title": "Finalize deck", "done": True},
        {"title": "Run demo", "done": True},
        {"title": "Tune README", "done": True},
        {"title": "Check Cloud Run health", "done": True},
        {"title": "Practice Q and A", "done": True},
    ]

    result = build_pomodoro_result(checklist)

    assert result["completed_items"] == 5
    assert result["rating_score"] == 5
    assert result["rating_emoji"] == "😄"
    assert result["rating_headline"] == "You did very well"
    assert "closed the session strongly" in result["feedback_message"]


def test_build_pomodoro_result_flags_underused_time():
    checklist = [
        {"title": "Fix API docs", "done": True},
        {"title": "Record demo", "done": False},
        {"title": "Polish mobile layout", "done": False},
        {"title": "Review copy", "done": False},
    ]

    result = build_pomodoro_result(checklist)

    assert result["completed_items"] == 1
    assert result["rating_score"] == 2
    assert result["rating_emoji"] == "😕"
    assert result["rating_headline"] == "This session needed a tighter scope"
    assert "Make the next session smaller and more specific." in result["feedback_message"]
