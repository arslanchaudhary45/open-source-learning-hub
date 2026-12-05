# Open Source Learning Hub

A platform where developers publish tutorials, projects, and learning
resources — with categories, difficulty levels, search and likes, so
the community can find the best material first.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Web app

```bash
python app.py
# open http://127.0.0.1:5000 (or set PORT=5001 python app.py)
```

The dashboard shows stat cards, a publish form, and a filterable,
searchable list of items (kind, level, category). Every item can be
liked or deleted from the table. The hub ships with five demo items so
the page is not empty on first run.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Architecture

- `learning_hub.py` — service layer: item storage in `hub.json`,
  validation, filtering/search, likes and stats; thin `cmd_*` CLI
  wrappers on top.
- `app.py` — Flask app: thin routes that call the service functions.
- `templates/` — Jinja templates (`base.html`, `index.html`).
- `static/` — shared `style.css` and `app.js`.
- `tests/test_learning_hub.py` — pytest unit tests for the service layer.

## CLI

```bash
python3 learning_hub.py --help
python3 learning_hub.py add "Intro to Git" "Ayesha Khan" --kind tutorial --category Tooling --level beginner --url https://example.com --description "Git basics."
python3 learning_hub.py list
python3 learning_hub.py list --kind tutorial --level beginner --search git
python3 learning_hub.py like 1
python3 learning_hub.py delete 1
python3 learning_hub.py stats
```
