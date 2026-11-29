
import sqlite3
import hashlib
import hmac
import os
import json

import secrets
import base64
from datetime import datetime, timedelta 




DB_NAME = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "mysterybox.db"
)


# ---------------- DATABASE CONNECTION ----------------



def get_connection():
    

    conn = sqlite3.connect(DB_NAME, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL") 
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
        "completed_levels": "INTEGER DEFAULT 0",
        "terms_accepted_at": "TEXT",
        "hide_from_board": "INTEGER DEFAULT 0",
        "gender": "TEXT DEFAULT 'Not mentioned'",
        "gender_asked": "INTEGER DEFAULT 0"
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

    if "logout_time" not in activity_columns:
        cursor.execute("ALTER TABLE login_activity ADD COLUMN logout_time TEXT")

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


    progress_columns = {
        row["name"]
        for row in cursor.execute("PRAGMA table_info(game_progress)").fetchall()
    }
    if "game_meta" not in progress_columns:
        cursor.execute("ALTER TABLE game_progress ADD COLUMN game_meta TEXT")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS game_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            played_at TEXT,
            category TEXT, topic TEXT, activity TEXT,
            difficulty TEXT, cat_level INTEGER,
            question TEXT, player_answer TEXT, correct_answer TEXT,
            is_correct INTEGER, xp_earned INTEGER, hint_used INTEGER
        )
    """)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_history_user ON game_history(username)"
    )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS category_progress (
            username TEXT NOT NULL,
            category TEXT NOT NULL,
            level INTEGER DEFAULT 1,
            correct INTEGER DEFAULT 0,
            wrong INTEGER DEFAULT 0,
            updated_at TEXT,
            PRIMARY KEY (username, category)
        )
    """)

    conn.commit()
    conn.close()


# ---------------- PLAYER REGISTRATION ----------------

def register_player(username, email, password, gender="Not mentioned"):
    conn = get_connection()

    username = username.strip()
    email = email.strip().lower()
    now = datetime.now().isoformat()

    try:
        existing = conn.execute("""
            SELECT username, email FROM players
            WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)
        """, (username, email)).fetchone()

        if existing:
            if existing["username"].lower() == username.lower():
                return False, "Username already exists."
            return False, "Email already registered."

        conn.execute("""
            INSERT INTO players
            (username, email, password, hearts, xp, coins,
             level, correct, wrong, hints_used, created_at,
             terms_accepted_at, gender, gender_asked)
            VALUES (?, ?, ?, 5, 0, 50, 1, 0, 0, 0, ?, ?, ?, 1)
        """, (username, email, hash_password(password), now, now, gender))

        conn.commit()
        return True, "Registration successful!"

    except sqlite3.IntegrityError as e:
        print("REGISTER ERROR:", e)          # shows in your terminal
        

        return False, f"Registration failed: {e}"
    # except sqlite3.IntegrityError:
    #     return False, "Username or email already exists."

    finally:
        conn.close()
        

# ---------------- EMAIL LOGIN ----------------

def authenticate_player(login_id, password):
    conn = get_connection()

    player = conn.execute("""
        SELECT username, email, password
        FROM players
        WHERE LOWER(email) = LOWER(?)
           OR LOWER(username) = LOWER(?)
    """, (login_id.strip(), login_id.strip())).fetchone()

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
            completed_levels, gender,
            COALESCE(gender_asked, 0) AS gender_asked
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
    """For the admin dashboard."""
    conn = get_connection()

    rows = conn.execute("""
        SELECT p.username, p.email, p.gender, p.created_at AS join_date,
               p.level, p.xp, p.coins, p.hearts, p.correct, p.wrong,
               ROUND(CASE WHEN p.correct + p.wrong > 0
                     THEN 100.0 * p.correct / (p.correct + p.wrong)
                     ELSE 0 END, 1) AS accuracy,
               (SELECT COUNT(*) FROM login_activity a
                WHERE a.username = p.username) AS total_logins,
               (SELECT MAX(login_time) FROM login_activity a
                WHERE a.username = p.username) AS last_login
        FROM players p
        
        ORDER BY last_login DESC
    """).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def get_login_history(username=None):
    conn = get_connection()
    sql = """
        SELECT username, email, login_time, logout_time, last_activity,
               ROUND((julianday(COALESCE(logout_time, last_activity))
                      - julianday(login_time)) * 1440, 1) AS minutes
        FROM login_activity
    """
    params = ()
    if username:
        sql += " WHERE username = ?"
        params = (username,)
    sql += " ORDER BY id DESC"
    rows = conn.execute(sql, params).fetchall()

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

def _pack_questions(questions):
    """Photos are bytes; turn them into text so they can be saved."""
    packed = []
    for q in questions:
        q = dict(q)
        img = q.get("image_data")
        if img and img.get("bytes"):
            img = dict(img)
            img["bytes_b64"] = base64.b64encode(img.pop("bytes")).decode()
            q["image_data"] = img
        packed.append(q)
    return packed


def _unpack_questions(questions):
    for q in questions:
        img = q.get("image_data")
        if img and img.get("bytes_b64"):
            img["bytes"] = base64.b64decode(img.pop("bytes_b64"))
    return questions


def save_game_progress(username, questions, game_index,
                       game_answered, game_finished, meta=None):
    conn = get_connection()

    conn.execute("""
        INSERT OR REPLACE INTO game_progress
        (username, game_questions, game_index, game_answered,
         game_finished, game_meta, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        username, json.dumps(_pack_questions(questions)), game_index,
        int(game_answered), int(game_finished),
        json.dumps(meta or {}), datetime.now().isoformat()
    ))
    
    conn.commit()
    conn.close()


def load_game_progress(username):
    conn = get_connection()
    row = conn.execute("""
        SELECT game_questions, game_index, game_answered,
               game_finished, game_meta, updated_at
        FROM game_progress WHERE username = ?
    """, (username,)).fetchone()

    conn.close()

    if not row:
        return None

    return {
        "questions": _unpack_questions(json.loads(row["game_questions"]))
                     if row["game_questions"] else [],
        "index": row["game_index"] or 0,
        "answered": bool(row["game_answered"]),
        "finished": bool(row["game_finished"]),
        "meta": json.loads(row["game_meta"]) if row["game_meta"] else {},
        "updated_at": row["updated_at"],
    }


def clear_game_progress(username):
    conn = get_connection()
    conn.execute("DELETE FROM game_progress WHERE username = ?", (username,))
    conn.commit()
    conn.close()

 # ---------------- TERMS ACCEPTANCE ----------------

def ensure_terms_column(conn):
    columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(players)").fetchall()
    }
    if "terms_accepted_at" not in columns:
        conn.execute("ALTER TABLE players ADD COLUMN terms_accepted_at TEXT")
        conn.commit()


def accept_terms(username):
    conn = get_connection()
    ensure_terms_column(conn)
    conn.execute("""
        UPDATE players
        SET terms_accepted_at = ?
        WHERE username = ?
    """, (datetime.now().isoformat(), username))
    conn.commit()
    conn.close()

# ---------------- USER REVIEWS ----------------

def create_review_table():
    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            rating INTEGER NOT NULL,
            description TEXT,
            created_at TEXT
        )
    """)

    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_reviews_username
        ON reviews(username)
    """)

    conn.commit()
    conn.close()


def add_review(username, rating, description):
    conn = get_connection()

    conn.execute("""
        INSERT INTO reviews
        (username, rating, description, created_at)
        VALUES (?, ?, ?, ?)
    """, (
        username,
        rating,
        description.strip(),
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()


def get_reviews(limit=50):
    conn = get_connection()

    rows = conn.execute("""
        SELECT id, username, rating, description, created_at
        FROM reviews
        ORDER BY id DESC
        LIMIT ?
    """, (limit,)).fetchall()

    conn.close()
    return [dict(row) for row in rows]


def get_user_review(username):
    """Returns this player's latest review, or None."""
    conn = get_connection()

    row = conn.execute("""
        SELECT id, username, rating, description, created_at
        FROM reviews
        WHERE username = ?
        ORDER BY id DESC
        LIMIT 1
    """, (username,)).fetchone()

    conn.close()
    return dict(row) if row else None


def save_review(username, rating, description):
    """One review per player: updates it if it exists, otherwise adds it."""
    rating = max(1, min(5, int(rating)))
    description = (description or "").strip()[:500]
    now = datetime.now().isoformat()

    conn = get_connection()

    existing = conn.execute(
        "SELECT id FROM reviews WHERE username = ? ORDER BY id DESC LIMIT 1",
        (username,)
    ).fetchone()

    if existing:
        conn.execute("""
            UPDATE reviews
            SET rating = ?, description = ?, created_at = ?
            WHERE id = ?
        """, (rating, description, now, existing["id"]))
    else:
        conn.execute("""
            INSERT INTO reviews (username, rating, description, created_at)
            VALUES (?, ?, ?, ?)
        """, (username, rating, description, now))

    conn.commit()
    conn.close()


def get_review_summary():
    """Average rating, total count and how many reviews per star."""
    conn = get_connection()

    rows = conn.execute("""
        SELECT rating, COUNT(*) AS total
        FROM reviews
        GROUP BY rating
    """).fetchall()

    conn.close()

    breakdown = {row["rating"]: row["total"] for row in rows}
    count = sum(breakdown.values())
    average = (
        sum(r * n for r, n in breakdown.items()) / count
        if count else 0
    )

    return {"average": average, "count": count, "breakdown": breakdown}


def delete_review(review_id):
    conn = get_connection()
    conn.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
    conn.commit()
    conn.close()


def delete_user_review(username):
    conn = get_connection()
    conn.execute("DELETE FROM reviews WHERE username = ?", (username,))
    conn.commit()
    conn.close()



def get_leaderboard(limit=50):
    conn = get_connection()

    rows = conn.execute("""
        SELECT username, level, xp, correct, wrong
        FROM players
        WHERE COALESCE(hide_from_board, 0) = 0
        ORDER BY xp DESC, correct DESC
        LIMIT ?
    """, (limit,)).fetchall()

    conn.close()
    return [dict(row) for row in rows]



def check_players():
    conn = get_connection()

    print("Database path:", os.path.abspath(DB_NAME))

    players = conn.execute(
        "SELECT username, email FROM players"
    ).fetchall()

    for player in players:
        print(dict(player))

    conn.close()


def set_leaderboard_hidden(username, hidden):
    conn = get_connection()

    conn.execute("""
        UPDATE players
        SET hide_from_board = ?
        WHERE username = ?
    """, (1 if hidden else 0, username))

    conn.commit()
    conn.close()


def get_hidden_players():
    conn = get_connection()

    rows = conn.execute("""
        SELECT username, level, xp
        FROM players
        WHERE COALESCE(hide_from_board, 0) = 1
        ORDER BY username
    """).fetchall()

    conn.close()
    return [dict(row) for row in rows]

def delete_player(username):
    conn = get_connection()

    conn.execute("DELETE FROM players WHERE username = ?", (username,))
    conn.execute("DELETE FROM game_history WHERE username = ?", (username,))
    conn.execute("DELETE FROM category_progress WHERE username = ?", (username,))
    conn.execute("DELETE FROM game_progress WHERE username = ?", (username,))

    conn.execute("DELETE FROM login_activity WHERE username = ?", (username,))
    conn.execute("DELETE FROM sessions WHERE username = ?", (username,))
    conn.execute("DELETE FROM reviews WHERE username = ?", (username,))
    conn.commit()
    conn.close()


def create_sessions_table():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            expires_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def create_session(username, days=30):
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    expires = (datetime.now() + timedelta(days=days)).isoformat()

    conn = get_connection()
    conn.execute(
        "INSERT INTO sessions (token_hash, username, expires_at) VALUES (?, ?, ?)",
        (token_hash, username, expires)
    )
    conn.commit()
    conn.close()
    return token


def get_user_from_token(token):
    if not token:
        return None
    token_hash = hashlib.sha256(str(token).encode()).hexdigest()

    conn = get_connection()
    row = conn.execute("""
        SELECT s.username, s.expires_at
        FROM sessions s
        JOIN players p ON p.username = s.username
        WHERE s.token_hash = ?
    """, (token_hash,)).fetchone()
    conn.close()

    if row and datetime.fromisoformat(row["expires_at"]) > datetime.now():
        return row["username"]
    return None


def delete_session(token):
    if not token:
        return
    token_hash = hashlib.sha256(str(token).encode()).hexdigest()
    conn = get_connection()
    conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
    conn.commit()
    conn.close()    


# ---------------- GOOGLE LOGIN ----------------

def get_or_create_google_player(email, name, reserved=None):
    """Returns the username for a Google account (creates it the first time).
    Returns None if the account is the reserved admin account."""
    conn = get_connection()
    email = email.strip().lower()
    reserved = (reserved or "").strip().lower()

    try:
        row = conn.execute(
            "SELECT username FROM players WHERE LOWER(email) = ?", (email,)
        ).fetchone()

        if row:
            if reserved and row["username"].lower() == reserved:
                return None
            return row["username"]

        base = "".join(
            ch for ch in (name or "") if ch.isalnum() or ch == " "
        ).strip().replace(" ", "_")

        if not base:
            base = email.split("@")[0]

        username = base
        counter = 1

        while (
            conn.execute(
                "SELECT 1 FROM players WHERE LOWER(username) = LOWER(?)",
                (username,)
            ).fetchone()
            or (reserved and username.lower() == reserved)
        ):
            counter += 1
            username = f"{base}{counter}"

        now = datetime.now().isoformat()

        conn.execute("""
            INSERT INTO players
            (username, email, password, hearts, xp, coins,
             level, correct, wrong, hints_used, created_at,
             terms_accepted_at)
            VALUES (?, ?, ?, 5, 0, 50, 1, 0, 0, 0, ?, ?)
        """, (
            username, email,
            hash_password(secrets.token_urlsafe(32)),
            now, now
        ))

        conn.commit()
        return username

    finally:
        conn.close()


# ---------------- GENDER ----------------

def set_gender(username, gender):
    if gender not in ("Male", "Female", "Not mentioned"):
        gender = "Not mentioned"
    conn = get_connection()
    conn.execute(
        "UPDATE players SET gender = ?, gender_asked = 1 WHERE username = ?",
        (gender, username)
    )
    conn.commit()
    conn.close()


# ---------------- LOGOUT / LAST SESSION ----------------

def record_logout(username):
    now = datetime.now().isoformat()
    conn = get_connection()
    conn.execute("""
        UPDATE login_activity SET logout_time = ?, last_activity = ?
        WHERE id = (SELECT MAX(id) FROM login_activity WHERE username = ?)
    """, (now, now, username))
    conn.commit()
    conn.close()


def get_last_session(username):
    """The visit BEFORE the current one."""
    conn = get_connection()
    row = conn.execute("""
        SELECT login_time, logout_time, last_activity
        FROM login_activity WHERE username = ?
        ORDER BY id DESC LIMIT 1 OFFSET 1
    """, (username,)).fetchone()
    conn.close()
    return dict(row) if row else None


# ---------------- GAME HISTORY ----------------

def add_game_history(username, category, topic, activity, difficulty,
                     cat_level, question, player_answer, correct_answer,
                     is_correct, xp_earned, hint_used):
    conn = get_connection()
    conn.execute("""
        INSERT INTO game_history
        (username, played_at, category, topic, activity, difficulty,
         cat_level, question, player_answer, correct_answer,
         is_correct, xp_earned, hint_used)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        username, datetime.now().isoformat(), category, topic, activity,
        difficulty, cat_level, question, player_answer, correct_answer,
        int(bool(is_correct)), xp_earned, int(bool(hint_used))
    ))
    conn.commit()
    conn.close()


def get_game_history(username=None, search=None, start=None, end=None,
                     category=None, correct=None, limit=5000):
    sql = "SELECT * FROM game_history WHERE 1=1"
    params = []
    if username:
        sql += " AND username = ?"
        params.append(username)
    if search:
        sql += " AND LOWER(username) LIKE ?"
        params.append(f"%{search.lower()}%")
    if start:
        sql += " AND DATE(played_at) >= ?"
        params.append(str(start))
    if end:
        sql += " AND DATE(played_at) <= ?"
        params.append(str(end))
    if category:
        sql += " AND category = ?"
        params.append(category)
    if correct is not None:
        sql += " AND is_correct = ?"
        params.append(1 if correct else 0)
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    conn = get_connection()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ---------------- CATEGORY LEVELS (1–100) ----------------

def get_category_levels(username):
    conn = get_connection()
    rows = conn.execute("""
        SELECT category, level, correct, wrong, updated_at
        FROM category_progress WHERE username = ?
    """, (username,)).fetchall()
    conn.close()
    return {r["category"]: dict(r) for r in rows}


def get_category_level(username, category):
    conn = get_connection()
    row = conn.execute("""
        SELECT level FROM category_progress
        WHERE username = ? AND category = ?
    """, (username, category)).fetchone()
    conn.close()
    return row["level"] if row else 1


def finish_category_round(username, category, correct, wrong, passed):
    """Saves a finished round. Returns the category level after it."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO category_progress
        (username, category, level, correct, wrong, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(username, category) DO UPDATE SET
            level = MIN(100, level + ?),
            correct = correct + excluded.correct,
            wrong = wrong + excluded.wrong,
            updated_at = excluded.updated_at
    """, (
        username, category, 2 if passed else 1, correct, wrong,
        datetime.now().isoformat(), 1 if passed else 0
    ))
    conn.commit()
    conn.close()
    return get_category_level(username, category)


# ---------------- BACKUPS ----------------

def backup_database(keep=10):
    """One automatic copy per day in a 'backups' folder."""
    folder = os.path.join(os.path.dirname(DB_NAME), "backups")
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(
        folder, f"mysterybox_{datetime.now():%Y-%m-%d}.db"
    )
    if not os.path.exists(target):
        src = get_connection()
        dst = sqlite3.connect(target)
        src.backup(dst)
        dst.close()
        src.close()
    files = sorted(f for f in os.listdir(folder) if f.endswith(".db"))
    for old in files[:-keep]:
        os.remove(os.path.join(folder, old))


def database_bytes():
    """A safe full copy of the database for download."""
    tmp = DB_NAME + ".download"
    src = get_connection()
    dst = sqlite3.connect(tmp)
    src.backup(dst)
    dst.close()
    src.close()
    with open(tmp, "rb") as f:
        data = f.read()
    os.remove(tmp)
    return data


create_tables()
create_review_table()
create_sessions_table()
backup_database()


if __name__ == "__main__":
    create_tables()
    check_players()