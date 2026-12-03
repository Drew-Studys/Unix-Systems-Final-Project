
"""Persistent game-specific Snake achievements.

Uses the arcade's existing achievements table and adds a small
per-player victory counter without changing existing tables.
"""

from backend import database


def _player_id(player):
    if not player or player.get("guest", False):
        return None
    return player.get("id")


def unlock_for_apples(player, apples_eaten):
    """Unlock milestones reached in the current Snake game."""
    player_id = _player_id(player)
    if player_id is None:
        return []

    milestones = (
        (1, "First Bite"),
        (25, "Hungry Snake"),
        (100, "Snake Champion"),
    )
    newly_unlocked = []
    for threshold, name in milestones:
        if apples_eaten >= threshold:
            if database.unlock_achievement(player_id, name):
                newly_unlocked.append(name)
    return newly_unlocked


def record_victory(player):
    """Record one full-board win and unlock Master/Legend as applicable.

    Call this exactly once after confirming the board is completely full.
    SQLite retains victory counts between arcade sessions.
    """
    player_id = _player_id(player)
    if player_id is None:
        return 0, []

    database.initialize_database()
    with database.get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS snake_victories (
                player_id INTEGER PRIMARY KEY,
                victories INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (player_id) REFERENCES players(id)
            )
        """)
        conn.execute("""
            INSERT INTO snake_victories (player_id, victories)
            VALUES (?, 1)
            ON CONFLICT(player_id) DO UPDATE
            SET victories = victories + 1
        """, (player_id,))
        row = conn.execute(
            "SELECT victories FROM snake_victories WHERE player_id = ?",
            (player_id,)
        ).fetchone()
        victories = row["victories"]

    newly_unlocked = []
    for threshold, name in ((1, "Snake Master"), (2, "Snake Legend")):
        if victories >= threshold:
            if database.unlock_achievement(player_id, name):
                newly_unlocked.append(name)

    return victories, newly_unlocked
