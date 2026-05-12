"""
init_db.py — Initializes the SQLite database with seed data.
Run once during Docker build via entrypoint.sh.
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "zenki.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT    NOT NULL UNIQUE,
    password TEXT    NOT NULL,
    role     TEXT    NOT NULL DEFAULT 'user'
);

CREATE TABLE IF NOT EXISTS posts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL,
    slug       TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS lore (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    title   TEXT NOT NULL,
    body    TEXT NOT NULL,
    hidden  INTEGER NOT NULL DEFAULT 0
);
"""

SEED_USERS = [
    # admin password is intentionally weak for the theme; the intended path is session forgery
    ("zenki",   "K3r0_is_my_guardian", "admin"),
    ("visitor", "letmein",              "user"),
]

SEED_POSTS = [
    (
        "Welcome to My World",
        "welcome",
        """In the space between realms, I built this place.
Zenki's World is a sanctuary — for lore, for memory, for the things the outside world forgets.
If you've found this, consider yourself invited. Or warned. I haven't decided yet.

— zenki""",
    ),
    (
        "The Pact of the Crimson Seal",
        "crimson-seal",
        """Long before the first gate was drawn, the spirits agreed to a pact.
Three seals, three guardians. Kero holds the first. The second was lost in the Void Fracture of '09.
The third... I keep close.

Some say the seals are just story. I know better.""",
    ),
    (
        "On the Nature of Bounded Realms",
        "bounded-realms",
        """Every realm has an edge. Even this one.
The trick is not to find the edge — it's to understand what lives just past it.
I've spent years mapping borders. Some were never meant to be found.

<!-- TODO: remove reference to /dev-notes before public launch -->
""",
    ),
    (
        "Fragment: The Warden's Log",
        "wardens-log",
        """Day 1: The gate held.
Day 7: Something tested the seal from the inside.
Day 14: I reinforced it with the old sigil. The one from the backup archive.
Day 21: Quiet. Too quiet.

I don't write what comes next.""",
    ),
]

SEED_LORE = [
    (
        "The Three Guardians",
        """Zenki's world is protected by three spirit guardians, each bound to a seal.
The first guardian, Kero, manifests as flame. He is loyal but impatient.
The second was unbound in the Fracture and wanders between realms, unnamed.
The third guardian has no form — only presence. It watches.""",
        0,
    ),
    (
        "The Void Fracture",
        """In the ninth year, the boundary between realms cracked.
Not broken — cracked. The difference matters.
A broken boundary is chaos. A cracked one leaks.
Things came through. Things left. Records were lost.
Zenki sealed it with a piece of herself. She hasn't spoken of it since.""",
        0,
    ),
    (
        "H̴i̷d̸d̵e̴n̷ C̸h̷a̶m̷b̴e̵r̷ — [ADMIN EYES ONLY]",
        """You found the hidden lore. Very well.

The world's deepest secret is not in the lore — it is in the system itself.
Every realm has a flag. Ours is no different.

The preview engine renders what you give it.
It does not question. It does not refuse.
Feed it the right incantation.

The flag is stored where only the root spirits may look:
  /flag.txt

You know what to do.""",
        1,
    ),
]


def init():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)

    for username, password, role in SEED_USERS:
        try:
            conn.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (username, password, role),
            )
        except sqlite3.IntegrityError:
            pass

    for title, slug, content in SEED_POSTS:
        existing = conn.execute("SELECT id FROM posts WHERE slug = ?", (slug,)).fetchone()
        if not existing:
            conn.execute(
                "INSERT INTO posts (title, slug, content) VALUES (?, ?, ?)",
                (title, slug, content),
            )

    for title, body, hidden in SEED_LORE:
        existing = conn.execute("SELECT id FROM lore WHERE title = ?", (title,)).fetchone()
        if not existing:
            conn.execute(
                "INSERT INTO lore (title, body, hidden) VALUES (?, ?, ?)",
                (title, body, hidden),
            )

    conn.commit()
    conn.close()
    print("[init_db] Database initialized successfully.")


if __name__ == "__main__":
    init()
