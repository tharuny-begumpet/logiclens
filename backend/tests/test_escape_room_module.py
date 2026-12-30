"""Tests for Signal Foundry supporting data: worlds seed integrity and world_unlocks."""

from __future__ import annotations

from scripts.seed_worlds import SEED_WORLDS


def test_seed_worlds_shape() -> None:
    """SEED_WORLDS must have exactly 7 entries with the required fields."""
    assert len(SEED_WORLDS) == 7
    slugs = {str(w["slug"]) for w in SEED_WORLDS}
    assert len(slugs) == 7, "All world slugs must be unique."

    for w in SEED_WORLDS:
        assert str(w["slug"]).strip(), "Every world needs a non-empty slug."
        assert str(w["title"]).strip(), "Every world needs a non-empty title."
        assert isinstance(w["order_index"], int), "order_index must be int."
        config = w.get("rooms_config_json", {})
        assert isinstance(config, dict), "rooms_config_json must be a dict."
        for room_key in ("room1", "room2", "room3", "room4", "room5"):
            assert room_key in config, f"World '{w['slug']}' is missing '{room_key}'."


def test_worlds_ordered_consecutively() -> None:
    """order_index must run 0–6 with no gaps."""
    indices = sorted(int(w["order_index"]) for w in SEED_WORLDS)
    assert indices == list(range(7)), "order_index must be 0,1,2,...,6."


def test_first_world_has_no_unlock_criteria() -> None:
    """The starter world (order_index=0) must be unlocked by default (unlock_criteria=None)."""
    starter = next(w for w in SEED_WORLDS if int(w["order_index"]) == 0)
    assert starter.get("unlock_criteria") is None, \
        "The starter world must have unlock_criteria=None so it auto-unlocks."


def test_subsequent_worlds_reference_valid_escape_slugs() -> None:
    """Worlds with order_index > 0 must reference a predecessor slug in unlock_criteria."""
    all_slugs = {str(w["slug"]) for w in SEED_WORLDS}
    for w in SEED_WORLDS:
        if int(w["order_index"]) == 0:
            continue
        criteria = w.get("unlock_criteria")
        assert isinstance(criteria, dict), \
            f"World '{w['slug']}' (order {w['order_index']}) must have dict unlock_criteria."
        ref = criteria.get("escape_world")
        assert ref in all_slugs, \
            f"World '{w['slug']}' references unknown predecessor slug '{ref}'."
