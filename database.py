
import sqlite3
import hashlib
import hmac
import os
import json
from datetime import datetime

DB_NAME = "mysterybox.db"


# ---------------- DATABASE CONNECTION ----------------

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- PASSWORD SECURITY ----------------

def hash_password(password):
    salt = os.urandom(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 310000
    )
    return salt.hex() + ":" + hashed.hex()


def verify_password(password, stored_password):
    try:
        salt_hex, hash_hex = stored_password.split(":")
        salt = bytes.fromhex(salt_hex)

        # Supports both old and new accounts.
        for iterations in (310000, 100000):
            hashed = hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"),
                salt, iterations
            )

            if hmac.compare_digest(hashed.hex(), hash_hex):
                return True

        return False

    except (ValueError, TypeError):
        return False


# ---------------- DATABASE TABLES ----------------

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            hearts INTEGER DEFAULT 5,
            xp INTEGER DEFAULT 0,
            coins INTEGER DEFAULT 50,
            level INTEGER DEFAULT 1,
            correct INTEGER DEFAULT 0,
            wrong INTEGER DEFAULT 0,
            hints_used INTEGER DEFAULT 0,
            created_at TEXT
        )
    """)

    # Add new columns without deleting existing player data.
    existing_columns = {
        row["name"]
        for row in cursor.execute("PRAGMA table_info(players)").fetchall()
    }

    new_columns = {
        "email": "TEXT",
        "profile_pic": "BLOB",
        "last_heart_lost": "TEXT",
        "completed_levels": "INTEGER DEFAULT 0"
    }

    
    for column, data_type in new_columns.items():
        if column not in existing_columns:
            cursor.execute(
                f"ALTER TABLE players ADD COLUMN {column} {data_type}"
            )

    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_players_email
        ON players(email)
        WHERE email IS NOT NULL
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS login_activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            login_time TEXT,
            last_activity TEXT
        )
    """)

    activity_columns = {
        row["name"]
        for row in cursor.execute(
            "PRAGMA table_info(login_activity)"
        ).fetchall()
    }

    if "email" not in activity_columns:
        cursor.execute(
            "ALTER TABLE login_activity ADD COLUMN email TEXT"
        )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS game_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            game_questions TEXT,
            game_index INTEGER DEFAULT 0,
            game_answered INTEGER DEFAULT 0,
            game_finished INTEGER DEFAULT 0,
            updated_at TEXT
        )
    """)

    conn.commit()
    conn.close()


# ---------------- PLAYER REGISTRATION ----------------

def register_player(username, email, password):
    conn = get_connection()

    try:
        conn.execute("""
            INSERT INTO players
            (username, email, password, hearts, xp, coins,
             level, correct, wrong, hints_used, created_at)
            VALUES (?, ?, ?, 5, 0, 50, 1, 0, 0, 0, ?)
        """, (
            username.strip(),
            email.strip().lower(),
            hash_password(password),
            datetime.now().isoformat()
        ))

        conn.commit()
        return True, "Registration successful!"

    except sqlite3.IntegrityError:
        return False, "Username or email already exists."

    finally:
        conn.close()


# ---------------- EMAIL LOGIN ----------------

def authenticate_player(email, password):
    conn = get_connection()

    player = conn.execute("""
        SELECT username, email, password
        FROM players
        WHERE email = ?
    """, (email.strip().lower(),)).fetchone()

    conn.close()

    if player and verify_password(password, player["password"]):
        return player["username"]

    return None


# ---------------- PLAYER DETAILS ----------------

def get_player_details(username):
    conn = get_connection()

    player = conn.execute("""
        SELECT id, username, email, hearts, xp, coins,
            level, correct, wrong, hints_used,
            created_at, profile_pic, last_heart_lost,
            completed_levels
        FROM players
        WHERE username = ?
    """, (username,)).fetchone()

    
    conn.close()

    return dict(player) if player else None


def update_profile_picture(username, image_bytes):
    conn = get_connection()

    conn.execute("""
        UPDATE players
        SET profile_pic = ?
        WHERE username = ?
    """, (image_bytes, username))

    conn.commit()
    conn.close()


# ---------------- LOGIN ACTIVITY ----------------

def record_login(username):
    conn = get_connection()

    player = conn.execute("""
        SELECT email FROM players WHERE username = ?
    """, (username,)).fetchone()

    now = datetime.now().isoformat()

    conn.execute("""
        INSERT INTO login_activity
        (username, email, login_time, last_activity)
        VALUES (?, ?, ?, ?)
    """, (
        username,
        player["email"] if player else None,
        now,
        now
    ))

    conn.commit()
    conn.close()


def update_last_activity(username):
    conn = get_connection()

    conn.execute("""
        UPDATE login_activity
        SET last_activity = ?
        WHERE id = (
            SELECT MAX(id)
            FROM login_activity
            WHERE username = ?
        )
    """, (datetime.now().isoformat(), username))

    conn.commit()
    conn.close()


def get_all_players():
    """For a protected administrator dashboard."""
    conn = get_connection()

    rows = conn.execute("""
        SELECT
            p.username,
            p.email,
            p.level,
            p.xp,
            p.hearts,
            p.correct,
            p.wrong,
            p.created_at,
            MAX(a.login_time) AS last_login
        FROM players p
        LEFT JOIN login_activity a
            ON p.username = a.username
        GROUP BY p.username
        ORDER BY last_login DESC
    """).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def get_login_history():
    conn = get_connection()

    rows = conn.execute("""
        SELECT username, email, login_time, last_activity
        FROM login_activity
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return [dict(row) for row in rows]


# ---------------- PLAYER PROGRESS ----------------

def save_player_progress(
    username, hearts, xp, coins, level,
    correct, wrong, hints_used, last_heart_lost=None
):
    conn = get_connection()

    conn.execute("""
        UPDATE players
        SET hearts = ?, xp = ?, coins = ?, level = ?,
            correct = ?, wrong = ?, hints_used = ?,
            last_heart_lost = ?,
            completed_levels = ?
        WHERE username = ?
    """, (
        hearts, xp, coins, level,
        correct, wrong, hints_used,
        last_heart_lost,
        max(0, level - 1),
        username
    ))

    conn.commit()
    conn.close()


def load_player_progress(username):
    player = get_player_details(username)

    if not player:
        return None

    return (
        player["hearts"],
        player["xp"],
        player["coins"],
        player["level"],
        player["correct"],
        player["wrong"],
        player["hints_used"],
        player["last_heart_lost"]
    )


# ---------------- GAME PROGRESS ----------------

def save_game_progress(
    username, questions, game_index,
    game_answered, game_finished
):
    conn = get_connection()

    conn.execute("""
        INSERT OR REPLACE INTO game_progress
        (username, game_questions, game_index,
         game_answered, game_finished, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        username,
        json.dumps(questions),
        game_index,
        int(game_answered),
        int(game_finished),
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()


def load_game_progress(username):
    conn = get_connection()

    result = conn.execute("""
        SELECT game_questions, game_index,
               game_answered, game_finished
        FROM game_progress
        WHERE username = ?
    """, (username,)).fetchone()

    conn.close()

    if not result:
        return None

    return (
        json.loads(result["game_questions"])
        if result["game_questions"] else [],
        result["game_index"],
        bool(result["game_answered"]),
        bool(result["game_finished"])
    )


# ---------------- INITIALIZE ----------------

create_tables()

