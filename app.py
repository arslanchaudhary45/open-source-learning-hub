#!/usr/bin/env python3
"""Open Source Learning Hub — web UI (Flask).

Thin routes only: each handler parses and validates its HTTP input,
calls one service function from :mod:`learning_hub`, then renders a
page or redirects. All rules (validation, ids, sorting, stats) live
in ``learning_hub.py``; nothing about items is decided here.

Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works exactly as before:
python3 learning_hub.py --help
"""

from __future__ import annotations

import os
import sys

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import learning_hub

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Open Source Learning Hub"
APP_TAGLINE = "Tutorials, projects and learning resources, published by developers"

KIND_BADGE = {"tutorial": "indigo", "project": "green", "resource": "amber"}
LEVEL_BADGE = {"beginner": "green", "intermediate": "amber", "advanced": "red"}


def with_badges(item: dict) -> dict:
    """Return a copy of ``item`` decorated with badge classes."""
    return {**item,
            "kind_badge": KIND_BADGE.get(item["kind"], "gray"),
            "level_badge": LEVEL_BADGE.get(item["level"], "gray")}


@app.context_processor
def inject_globals() -> dict:
    """Make the app name and tagline available to every template."""
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index() -> str:
    """Dashboard: stat cards, publish form and the item list."""
    kind = request.args.get("kind", "all")
    level = request.args.get("level", "all")
    category = request.args.get("category", "all")
    search = request.args.get("search", "")
    try:
        items = learning_hub.list_items(kind, level, category, search)
        stats = learning_hub.hub_stats()
        cats = learning_hub.categories()
    except learning_hub.HubError as exc:
        flash(str(exc), "error")
        items, stats, cats = [], {"total": 0, "tutorials": 0, "projects": 0,
                                  "resources": 0, "likes": 0}, []
    rows = [with_badges(i) for i in items]
    return render_template("index.html", items=rows, stats=stats,
                           categories=cats, kind=kind, level=level,
                           category=category, search=search,
                           kinds=learning_hub.KINDS,
                           levels=learning_hub.LEVELS)


@app.route("/add", methods=["POST"])
def add() -> str:
    """Publish an item from the dashboard form, then go back."""
    try:
        item = learning_hub.add_item(
            request.form.get("title", ""),
            request.form.get("author", ""),
            request.form.get("kind", "tutorial"),
            request.form.get("category", ""),
            request.form.get("level", "beginner"),
            request.form.get("url", ""),
            request.form.get("description", ""))
    except learning_hub.HubError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Published [{item['id']}] {item['title']!r}.", "success")
    return redirect(url_for("index"))


@app.route("/like/<int:item_id>", methods=["POST"])
def like(item_id: int) -> str:
    """Like an item, then go back to the list."""
    try:
        item = learning_hub.like_item(item_id)
    except learning_hub.HubError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Liked {item['title']!r} — now {item['likes']} likes.", "success")
    return redirect(url_for("index"))


@app.route("/delete/<int:item_id>", methods=["POST"])
def delete(item_id: int) -> str:
    """Delete an item, then go back to the list."""
    try:
        item = learning_hub.delete_item(item_id)
    except learning_hub.HubError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted item [{item['id']}] {item['title']!r}.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
