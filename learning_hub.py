#!/usr/bin/env python3
"""Open Source Learning Hub — publish tutorials, projects and learning
resources for developers.

Architecture
------------
This module is the **service layer**: pure functions that own the data
and the rules (``load_items`` / ``save_items`` plus ``add_item``,
``like_item``, ``delete_item``, ``list_items`` and ``hub_stats``).
They raise :class:`HubError` on bad input or a missing item instead of
printing or exiting, so the command-line app and the Flask web app
(``app.py``) can both use them.

The ``cmd_*`` functions at the bottom are the thin command-line
wrappers: they turn parsed arguments into service calls and print the
results. ``app.py`` does the same for HTTP requests.

Items are stored in ``hub.json`` next to this file. Standard library
only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hub.json")

KINDS = ("tutorial", "project", "resource")
LEVELS = ("beginner", "intermediate", "advanced")

SEED_ITEMS = [
    {
        "id": 1,
        "title": "Flask in an Afternoon",
        "author": "Ayesha Khan",
        "kind": "tutorial",
        "category": "Web Development",
        "level": "beginner",
        "url": "https://flask.palletsprojects.com/en/stable/quickstart/",
        "description": "Build your first Flask app: routing, templates and forms.",
        "likes": 42,
        "created": "2026-11-01",
    },
    {
        "id": 2,
        "title": "Build a REST API with FastAPI",
        "author": "Bilal Ahmed",
        "kind": "tutorial",
        "category": "Web Development",
        "level": "intermediate",
        "url": "https://fastapi.tiangolo.com/tutorial/",
        "description": "Typed endpoints, validation and automatic docs with FastAPI.",
        "likes": 35,
        "created": "2026-11-05",
    },
    {
        "id": 3,
        "title": "Python Data Structures Visualizer",
        "author": "Sara Malik",
        "kind": "project",
        "category": "Data Structures",
        "level": "intermediate",
        "url": "https://github.com/example/ds-visualizer",
        "description": "A beginner-friendly project: animate lists, stacks and queues.",
        "likes": 28,
        "created": "2026-11-10",
    },
    {
        "id": 4,
        "title": "Git & GitHub Cheat Sheet",
        "author": "Usman Tariq",
        "kind": "resource",
        "category": "Tooling",
        "level": "beginner",
        "url": "https://education.github.com/git-cheat-sheet-education.pdf",
        "description": "The essential Git commands on one page, with examples.",
        "likes": 57,
        "created": "2026-11-12",
    },
    {
        "id": 5,
        "title": "Intro to Machine Learning with scikit-learn",
        "author": "Hira Shahid",
        "kind": "tutorial",
        "category": "Machine Learning",
        "level": "advanced",
        "url": "https://scikit-learn.org/stable/getting_started.html",
        "description": "From datasets to trained models: classification end to end.",
        "likes": 19,
        "created": "2026-11-18",
    },
]


class HubError(ValueError):
    """Raised when a hub operation is invalid (bad input, missing item)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_items() -> list[dict]:
    """Load all items from :data:`DATA_FILE`.

    Returns the seed demo data when the file does not exist yet, and an
    empty list when it is corrupted (a warning is printed to stderr).
    """
    if not os.path.exists(DATA_FILE):
        return [dict(item) for item in SEED_ITEMS]
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting with an "
                  "empty list.", file=sys.stderr)
            return []
    return data if isinstance(data, list) else []


def save_items(items: list[dict]) -> None:
    """Persist ``items`` to :data:`DATA_FILE` as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Pure helpers (no I/O)
# ---------------------------------------------------------------------------

def next_id(items: list[dict]) -> int:
    """Return the next free item id for ``items``."""
    return max((i["id"] for i in items), default=0) + 1


def find_item(items: list[dict], item_id: int) -> dict | None:
    """Return the item with ``item_id``, or ``None`` when it is missing."""
    for item in items:
        if item["id"] == item_id:
            return item
    return None


def format_item(item: dict) -> str:
    """Render one item as a multi-line string for the command line."""
    return (
        f"[{item['id']}] {item['title']} ({item['kind']}, {item['level']})\n"
        f"    by {item['author']} | {item['category']} | "
        f"likes: {item['likes']} | {item['created']}\n"
        f"    {item['description']}\n"
        f"    {item['url']}"
    )


# ---------------------------------------------------------------------------
# Service operations
# ---------------------------------------------------------------------------

def add_item(title: str, author: str, kind: str, category: str,
             level: str = "beginner", url: str = "",
             description: str = "") -> dict:
    """Create an item, persist it and return it.

    Raises :class:`HubError` when the title, author or category is
    blank, or when ``kind`` / ``level`` is not a known value.
    """
    title = title.strip()
    author = author.strip()
    category = category.strip()
    if not title:
        raise HubError("Title is required.")
    if not author:
        raise HubError("Author is required.")
    if not category:
        raise HubError("Category is required.")
    if kind not in KINDS:
        raise HubError(f"Invalid kind {kind!r}: expected one of "
                       f"{', '.join(KINDS)}.")
    if level not in LEVELS:
        raise HubError(f"Invalid level {level!r}: expected one of "
                       f"{', '.join(LEVELS)}.")
    items = load_items()
    item = {
        "id": next_id(items),
        "title": title,
        "author": author,
        "kind": kind,
        "category": category,
        "level": level,
        "url": url.strip(),
        "description": description.strip(),
        "likes": 0,
        "created": date.today().isoformat(),
    }
    items.append(item)
    save_items(items)
    return item


def list_items(kind: str = "all", level: str = "all",
               category: str = "all", search: str = "") -> list[dict]:
    """Return items filtered by kind/level/category and search text.

    Results are sorted by likes, highest first. Raises
    :class:`HubError` on an unknown filter value.
    """
    if kind not in KINDS + ("all",):
        raise HubError(f"Invalid kind {kind!r}: expected one of "
                       f"{', '.join(KINDS)} or 'all'.")
    if level not in LEVELS + ("all",):
        raise HubError(f"Invalid level {level!r}: expected one of "
                       f"{', '.join(LEVELS)} or 'all'.")
    items = load_items()
    if kind != "all":
        items = [i for i in items if i["kind"] == kind]
    if level != "all":
        items = [i for i in items if i["level"] == level]
    if category != "all":
        items = [i for i in items
                 if i["category"].lower() == category.lower()]
    query = search.strip().lower()
    if query:
        items = [i for i in items
                 if query in i["title"].lower()
                 or query in i["description"].lower()
                 or query in i["author"].lower()]
    items.sort(key=lambda i: (-i["likes"], i["title"].lower()))
    return items


def categories() -> list[str]:
    """Return the sorted list of categories used by stored items."""
    return sorted({i["category"] for i in load_items()})


def hub_stats() -> dict[str, int]:
    """Return ``{"total", "tutorials", "projects", "resources", "likes"}``."""
    items = load_items()
    return {
        "total": len(items),
        "tutorials": sum(1 for i in items if i["kind"] == "tutorial"),
        "projects": sum(1 for i in items if i["kind"] == "project"),
        "resources": sum(1 for i in items if i["kind"] == "resource"),
        "likes": sum(i["likes"] for i in items),
    }


def like_item(item_id: int) -> dict:
    """Add one like to an item and return it.

    Raises :class:`HubError` when the item is missing.
    """
    items = load_items()
    item = find_item(items, item_id)
    if item is None:
        raise HubError(f"No item with id {item_id}.")
    item["likes"] += 1
    save_items(items)
    return item


def delete_item(item_id: int) -> dict:
    """Delete an item and return it.

    Raises :class:`HubError` when the item is missing.
    """
    items = load_items()
    item = find_item(items, item_id)
    if item is None:
        raise HubError(f"No item with id {item_id}.")
    items.remove(item)
    save_items(items)
    return item


# ---------------------------------------------------------------------------
# Command-line wrappers (thin: arguments -> service -> printed output)
# ---------------------------------------------------------------------------

def cmd_add(args: argparse.Namespace) -> int:
    """Add an item from parsed CLI arguments."""
    try:
        item = add_item(args.title, args.author, args.kind, args.category,
                        args.level, args.url, args.description)
    except HubError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added item [{item['id']}] {item['title']!r} ({item['kind']}).")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    """List items from parsed CLI arguments."""
    try:
        items = list_items(args.kind, args.level, args.category, args.search)
    except HubError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if not items:
        print("No items found.")
        return 0
    for item in items:
        print(format_item(item))
    return 0


def cmd_like(args: argparse.Namespace) -> int:
    """Like an item from parsed CLI arguments."""
    try:
        item = like_item(args.id)
    except HubError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Liked [{item['id']}] {item['title']!r} — now {item['likes']} likes.")
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    """Delete an item from parsed CLI arguments."""
    try:
        item = delete_item(args.id)
    except HubError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted item [{item['id']}] {item['title']!r}.")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    """Show hub stats from parsed CLI arguments."""
    stats = hub_stats()
    print(f"Total items: {stats['total']}")
    print(f"Tutorials: {stats['tutorials']} | Projects: {stats['projects']} "
          f"| Resources: {stats['resources']}")
    print(f"Total likes: {stats['likes']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="learning_hub.py",
        description="Open Source Learning Hub — publish tutorials, projects "
                    "and learning resources.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Publish a new item.")
    p_add.add_argument("title", help="Item title.")
    p_add.add_argument("author", help="Author name.")
    p_add.add_argument("--kind", choices=KINDS, default="tutorial",
                       help="Kind: tutorial, project or resource.")
    p_add.add_argument("--category", required=True, help="Category.")
    p_add.add_argument("--level", choices=LEVELS, default="beginner",
                       help="Difficulty level.")
    p_add.add_argument("--url", default="", help="Link to the item.")
    p_add.add_argument("--description", default="", help="Short description.")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="List items.")
    p_list.add_argument("--kind", choices=KINDS + ("all",), default="all",
                        help="Filter by kind.")
    p_list.add_argument("--level", choices=LEVELS + ("all",), default="all",
                        help="Filter by level.")
    p_list.add_argument("--category", default="all", help="Filter by category.")
    p_list.add_argument("--search", default="", help="Search title/description/author.")
    p_list.set_defaults(func=cmd_list)

    p_like = sub.add_parser("like", help="Like an item.")
    p_like.add_argument("id", type=int, help="Item id.")
    p_like.set_defaults(func=cmd_like)

    p_delete = sub.add_parser("delete", help="Delete an item.")
    p_delete.add_argument("id", type=int, help="Item id.")
    p_delete.set_defaults(func=cmd_delete)

    p_stats = sub.add_parser("stats", help="Show hub statistics.")
    p_stats.set_defaults(func=cmd_stats)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
