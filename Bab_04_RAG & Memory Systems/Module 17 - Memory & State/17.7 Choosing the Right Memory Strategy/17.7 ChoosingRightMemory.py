from typing import Any


def recommend_memory_strategy(
    expected_turns_per_session: int,
    sessions_per_user: int,
    needs_entity_tracking: bool,
    privacy_sensitive: bool,
) -> dict[str, Any]:
    """Recommend a primary memory strategy and any useful add-ons."""
    if expected_turns_per_session < 0:
        raise ValueError("expected_turns_per_session must be non-negative.")
    if sessions_per_user < 1:
        raise ValueError("sessions_per_user must be at least 1.")

    if expected_turns_per_session <= 20:
        primary = "WindowMemory"
        reason = "Short sessions fit in the context window."
    elif expected_turns_per_session <= 100:
        primary = "SummaryMemory"
        reason = "Medium sessions benefit from compressing older context."
    else:
        primary = "VectorMemory"
        reason = "Long sessions need semantic retrieval to limit context growth."

    recommendations: list[dict[str, str]] = [
        {"strategy": primary, "reason": reason}
    ]
    if needs_entity_tracking:
        recommendations.append(
            {
                "strategy": "EntityMemory (add-on)",
                "reason": "Track structured facts about people, products, and concepts.",
            }
        )
    if sessions_per_user > 1:
        recommendations.append(
            {
                "strategy": "PersistentSession (SQLite or PostgreSQL)",
                "reason": "Returning users need cross-session persistence.",
            }
        )
    if privacy_sensitive:
        recommendations.append(
            {
                "note": (
                    "Use local storage, such as SQLite or local ChromaDB, "
                    "instead of a hosted vector database."
                )
            }
        )

    return {
        "primary": primary,
        "all_strategies": recommendations,
        "session_turns": expected_turns_per_session,
        "multi_session": sessions_per_user > 1,
    }


examples = [
    (8, 1, False, False, "simple chatbot"),
    (50, 5, True, False, "customer support"),
    (500, 20, True, True, "privacy-sensitive personal assistant"),
]

for turns, sessions, entities, private, description in examples:
    recommendation = recommend_memory_strategy(
        expected_turns_per_session=turns,
        sessions_per_user=sessions,
        needs_entity_tracking=entities,
        privacy_sensitive=private,
    )
    print(
        f"Scenario: {description} "
        f"(turns={turns}, sessions={sessions}, "
        f"entity tracking={entities}, privacy-sensitive={private})"
    )
    print(f"Primary: {recommendation['primary']}")
    for item in recommendation["all_strategies"]:
        if "strategy" in item:
            print(f" + {item['strategy']}: {item['reason']}")
        else:
            print(f" Note: {item['note']}")
    print()
