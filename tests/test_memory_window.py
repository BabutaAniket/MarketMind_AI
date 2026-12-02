from marketmind.memory_window import MAX_HISTORY_CHARS, MAX_HISTORY_MESSAGES, trim_conversation_history


def test_history_window_keeps_recent_messages_and_redacts_contact_details():
    messages = [
        {"role": "user" if index % 2 == 0 else "assistant", "content": f"Earlier turn {index}"}
        for index in range(MAX_HISTORY_MESSAGES + 3)
    ]
    messages[-1]["content"] = "Please follow up with me at aniket@example.com."

    kept, stats = trim_conversation_history(messages)

    assert len(kept) == MAX_HISTORY_MESSAGES
    assert kept[0]["content"] == "Earlier turn 3"
    assert kept[-1]["content"] == "Please follow up with me at [EMAIL_REDACTED]"
    assert stats == {
        "provided_messages": MAX_HISTORY_MESSAGES + 3,
        "retained_messages": MAX_HISTORY_MESSAGES,
        "retained_characters": sum(len(item["content"]) for item in kept),
    }
    assert stats["retained_characters"] <= MAX_HISTORY_CHARS


def test_history_window_drops_old_turns_to_stay_within_character_budget():
    messages = [
        {"role": "user", "content": "old"},
        {"role": "assistant", "content": "x" * MAX_HISTORY_CHARS},
        {"role": "user", "content": "latest question"},
    ]

    kept, stats = trim_conversation_history(messages)

    assert kept == [{"role": "user", "content": "latest question"}]
    assert stats["retained_characters"] == len("latest question")
