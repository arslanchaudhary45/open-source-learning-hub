"""Unit tests for the Open Source Learning Hub service layer.

Run from the project folder with:

    pip install -r requirements-dev.txt
    pytest

Tests use a temporary data file (``learning_hub.DATA_FILE`` is pointed
at ``tmp_path``), so they never touch the real ``hub.json``.
"""

from __future__ import annotations

import json
from datetime import date

import pytest

import learning_hub


@pytest.fixture(autouse=True)
def isolated_data_file(tmp_path, monkeypatch):
    """Point the service at a fresh empty temporary data file per test."""
    data_file = tmp_path / "hub.json"
    data_file.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(learning_hub, "DATA_FILE", str(data_file))


def test_seed_items_present_when_no_file(tmp_path, monkeypatch):
    """The hub ships with demo items when no data file exists yet."""
    monkeypatch.setattr(learning_hub, "DATA_FILE",
                        str(tmp_path / "missing-hub.json"))
    items = learning_hub.load_items()
    assert len(items) == 5
    assert items[0]["title"] == "Flask in an Afternoon"


def test_add_item_defaults():
    """A new item gets an id, zero likes and today's date."""
    item = learning_hub.add_item("Intro to Git", "Ayesha", "tutorial",
                                 "Tooling")
    assert item["id"] == 1
    assert item["title"] == "Intro to Git"
    assert item["level"] == "beginner"
    assert item["likes"] == 0
    assert item["created"] == date.today().isoformat()


def test_add_item_stores_fields():
    """All given fields are stored, stripped of surrounding spaces."""
    item = learning_hub.add_item("  FastAPI  ", "  Bilal ", "project",
                                 " Web ", level="advanced",
                                 url="https://example.com",
                                 description="  Build APIs. ")
    assert item["title"] == "FastAPI"
    assert item["author"] == "Bilal"
    assert item["category"] == "Web"
    assert item["level"] == "advanced"
    assert item["url"] == "https://example.com"


def test_add_item_rejects_blank_fields():
    """Blank title, author or category is refused."""
    with pytest.raises(learning_hub.HubError, match="Title is required"):
        learning_hub.add_item("  ", "A", "tutorial", "C")
    with pytest.raises(learning_hub.HubError, match="Author is required"):
        learning_hub.add_item("T", "  ", "tutorial", "C")
    with pytest.raises(learning_hub.HubError, match="Category is required"):
        learning_hub.add_item("T", "A", "tutorial", "  ")


def test_add_item_rejects_bad_kind_and_level():
    """Unknown kind or level values are refused."""
    with pytest.raises(learning_hub.HubError, match="Invalid kind"):
        learning_hub.add_item("T", "A", "video", "C")
    with pytest.raises(learning_hub.HubError, match="Invalid level"):
        learning_hub.add_item("T", "A", "tutorial", "C", level="expert")


def test_list_items_filters_and_search():
    """Kind, level, category and search filters all work."""
    learning_hub.add_item("Git Basics", "A", "tutorial", "Tooling")
    learning_hub.add_item("ML Project", "B", "project", "ML", level="advanced")
    assert [i["title"] for i in learning_hub.list_items(kind="project")] == ["ML Project"]
    assert [i["title"] for i in learning_hub.list_items(level="advanced")] == ["ML Project"]
    assert [i["title"] for i in learning_hub.list_items(category="tooling")] == ["Git Basics"]
    assert [i["title"] for i in learning_hub.list_items(search="git")] == ["Git Basics"]


def test_list_items_sorted_by_likes():
    """Most-liked items come first."""
    learning_hub.add_item("Unliked", "A", "tutorial", "C")
    liked = learning_hub.add_item("Liked", "B", "tutorial", "C")
    learning_hub.like_item(liked["id"])
    assert learning_hub.list_items()[0]["title"] == "Liked"


def test_list_items_rejects_bad_filter():
    """Unknown filter values raise instead of silently misbehaving."""
    with pytest.raises(learning_hub.HubError, match="Invalid kind"):
        learning_hub.list_items(kind="video")
    with pytest.raises(learning_hub.HubError, match="Invalid level"):
        learning_hub.list_items(level="expert")


def test_categories_lists_used_categories():
    """Categories are the sorted set of stored categories."""
    learning_hub.add_item("A", "X", "tutorial", "Zebra")
    learning_hub.add_item("B", "X", "tutorial", "Apple")
    assert learning_hub.categories() == ["Apple", "Zebra"]


def test_hub_stats_counts():
    """Stats count kinds and total likes."""
    stats = learning_hub.hub_stats()
    assert stats["total"] == 0
    learning_hub.add_item("T", "A", "tutorial", "C")
    learning_hub.add_item("P", "A", "project", "C")
    learning_hub.like_item(2)
    stats = learning_hub.hub_stats()
    assert stats["total"] == 2
    assert stats["tutorials"] == 1
    assert stats["projects"] == 1
    assert stats["likes"] == 1


def test_like_item_increments():
    """Liking adds one like at a time."""
    learning_hub.add_item("T", "A", "tutorial", "C")
    item = learning_hub.like_item(1)
    assert item["likes"] == 1
    assert learning_hub.like_item(1)["likes"] == 2


def test_like_missing_raises():
    """Liking a missing item is an error."""
    with pytest.raises(learning_hub.HubError, match="No item with id 9"):
        learning_hub.like_item(9)


def test_delete_item_removes_and_missing_raises():
    """Deleting removes the item; a missing id is an error."""
    learning_hub.add_item("Gone", "A", "tutorial", "C")
    deleted = learning_hub.delete_item(1)
    assert deleted["title"] == "Gone"
    assert learning_hub.load_items() == []
    with pytest.raises(learning_hub.HubError, match="No item with id 1"):
        learning_hub.delete_item(1)


def test_load_items_survives_corrupted_file(tmp_path, monkeypatch):
    """A corrupted hub.json starts empty instead of crashing."""
    bad_file = tmp_path / "hub.json"
    bad_file.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(learning_hub, "DATA_FILE", str(bad_file))
    assert learning_hub.load_items() == []


def test_save_and_load_round_trip():
    """Saved items load back exactly."""
    learning_hub.add_item("Round trip", "A", "resource", "C")
    stored = json.loads(open(learning_hub.DATA_FILE, encoding="utf-8").read())
    assert stored[0]["title"] == "Round trip"
    assert learning_hub.load_items()[0]["title"] == "Round trip"
