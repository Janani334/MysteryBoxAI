
import os
import random
import json
import hmac
import re
import difflib
import requests
import pandas as pd


import streamlit as st
import database as db

if not hasattr(db, "get_last_session"):
    import importlib
    db = importlib.reload(db)

import streamlit.components.v1 as components



import time
from PIL import Image, ImageOps
from streamlit_cookies_controller import CookieController

from io import BytesIO
from pathlib import Path
from html import unescape, escape
from datetime import datetime, timedelta
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate



# ---------------- CONFIGURATION ----------------


load_dotenv(override=True)



st.set_page_config(
    page_title="MysteryBox AI | Detective Agency",
    page_icon="🕵️",
    layout="wide",
    initial_sidebar_state="expanded"
)



# ---------------- AI CONNECTION ----------------


api_key = os.getenv("GOOGLE_API_KEY")


ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "").strip().lower()
ADMIN_PASSCODE = os.getenv("ADMIN_PASSCODE", "").strip()


if not api_key:
    st.error("Gemini API key not found. Please check your .env file.")
    st.stop()


@st.cache_resource(show_spinner=False)
def get_llm(key):
    return ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        google_api_key=key,
        temperature=0.8
    )


llm = get_llm(api_key)

# ---------------- USER AUTHENTICATION ----------------

if "current_user" not in st.session_state:
    st.session_state.current_user = None


def load_user_progress(username):
    progress = db.load_player_progress(username)

    if progress:
        (
            hearts, xp, coins, level,
            correct, wrong, hints_used, last_heart
        ) = progress

        st.session_state.hearts = hearts
        st.session_state.xp = xp
        st.session_state.coins = coins
        st.session_state.level = level
        st.session_state.correct = correct
        st.session_state.wrong = wrong
        st.session_state.hints_used = hints_used

        st.session_state.last_heart_lost = (
            datetime.fromisoformat(last_heart)
            if last_heart else None
        )

        # ---------- "Welcome back" info (the visit before this one) ----------
        st.session_state.welcome_back = db.get_last_session(username)

        # ---------- Restore an unfinished game (same question, same photo) ----------
        saved = db.load_game_progress(username)
        if saved and saved["questions"] and not saved["finished"]:
            meta = saved["meta"]
            st.session_state.game_questions = saved["questions"]
            st.session_state.game_index = saved["index"]
            st.session_state.game_answered = saved["answered"]
            st.session_state.game_finished = False
            st.session_state.game_feedback = meta.get("feedback", "")
            st.session_state.game_hint_visible = meta.get("hint_visible", False)
            st.session_state.game_category = meta.get("category", "")
            st.session_state.game_topic = meta.get("topic", "")
            st.session_state.game_activity = meta.get("activity", "")
            st.session_state.game_difficulty = meta.get("difficulty", "Easy")
            st.session_state.game_cat_level = meta.get("cat_level", 1)
            st.session_state.round_correct = meta.get("round_correct", 0)
            st.session_state.round_wrong = meta.get("round_wrong", 0)
            st.session_state.game_round = meta.get("round", 0) + 1
            st.session_state.resumed_game = True


cookie_controller = CookieController()


def google_user_email():
    """Returns the Google email if the visitor signed in with Google."""
    try:
        if st.user.is_logged_in:
            return getattr(st.user, "email", None)
    except Exception:
        pass
    return None


if not st.session_state.current_user and not st.session_state.get("logged_out"):
    saved_token = cookie_controller.get("mb_token")
    saved_user = db.get_user_from_token(saved_token)

    if saved_user:
        db.record_login(saved_user)
        st.session_state.current_user = saved_user
        load_user_progress(saved_user)
        st.rerun()



    # ---------- ADMIN TAB (same indent as login_tab / signup_tab) ----------

if not st.session_state.current_user:

    st.title("🕵️ Welcome to MysteryBox AI")
    st.subheader("Your detective journey starts here!")

    login_tab, signup_tab, admin_tab = st.tabs(
        ["🔐 Login", "📝 Create Account", "🛡️ Admin Login"]
    )

    # ---------------- NORMAL LOGIN ----------------
    with login_tab:

        with st.form("login_form"):

            login_id = st.text_input("Gmail or Username")
            login_password = st.text_input("Password", type="password")

            login_button = st.form_submit_button(
                "LOGIN", use_container_width=True
            )

        if login_button:

            username = db.authenticate_player(login_id, login_password)

            if username and ADMIN_USERNAME and username.lower() == ADMIN_USERNAME:
                st.error("Invalid Gmail/username or password.")

            elif username:

                db.record_login(username)

                token = db.create_session(username, days=365)
                cookie_controller.set(
                    "mb_token", token, max_age=365 * 24 * 3600
                )

                st.session_state.current_user = username
                st.session_state.logged_out = False

                load_user_progress(username)


                st.success("Login successful!")
                time.sleep(1)
                st.rerun()

            else:
                st.error("Invalid Gmail/username or password.")

        st.caption("By continuing you accept the Terms and Conditions.")

    # ---------------- CREATE ACCOUNT ----------------
    with signup_tab:

        st.markdown("### 📝 Create Your Detective Account")

        with st.form("signup_form"):

            new_email = st.text_input(
                "Gmail Address", placeholder="example@gmail.com"
            )
            new_username = st.text_input("Choose Username")
            new_password = st.text_input("Create Password", type="password")
            confirm_password = st.text_input("Confirm Password", type="password")

            new_gender = st.radio(
                "Gender (for your default avatar)",
                ["Male", "Female", "Prefer not to say"],
                horizontal=True
            )

            with st.expander("📜 Terms and Conditions"):


                st.markdown("""
                **MysteryBox AI – Terms and Conditions**

                1. Users must provide accurate account information.
                2. Users are responsible for keeping their passwords secure.
                3. Do not share harmful, illegal, or inappropriate content.
                4. Game progress and account details are stored to
                   provide a continuous gaming experience.
                5. Ratings and reviews should be honest and respectful.
                6. Do not attempt to access another user's account.
                7. The application may be updated to improve its features.
                8. By using MysteryBox AI, users agree to these terms.
                """)

            accepted_terms = st.checkbox(
                "I have read and accept the Terms and Conditions."
            )

            signup_button = st.form_submit_button(
                "CREATE ACCOUNT", use_container_width=True
            )

        if signup_button:

            if not new_email.lower().endswith("@gmail.com"):
                st.error("Please enter a valid Gmail address.")

            elif not new_username.strip():
                st.error("Please enter a username.")

            elif len(new_password) < 8:
                st.error("Password must contain at least 8 characters.")

            elif new_password != confirm_password:
                st.error("Passwords do not match.")

            elif not accepted_terms:
                st.error("Please accept the Terms and Conditions.")

            else:

                success, message = db.register_player(
                    new_username, new_email, new_password,
                    "Not mentioned" if new_gender == "Prefer not to say"
                    else new_gender
                )

                if success:
                    st.success("Account created! Please log in.")
                else:
                    st.error(message)

    # ---------------- ADMIN LOGIN ----------------


    with admin_tab:

        st.markdown("### 🛡️ Admin Login")
        st.caption("Only for the app owner.")

        with st.form("admin_login_form"):

            admin_id = st.text_input("Admin username or Gmail")
            admin_password = st.text_input("Admin password", type="password")

            admin_passcode = ""

            if ADMIN_PASSCODE:
                admin_passcode = st.text_input("Admin passcode", type="password")

            admin_button = st.form_submit_button(
                "ADMIN LOGIN", use_container_width=True
            )

        if admin_button:

            username = db.authenticate_player(admin_id, admin_password)

            passcode_ok = (
                not ADMIN_PASSCODE
                or hmac.compare_digest(
                    admin_passcode.encode(), ADMIN_PASSCODE.encode()
                )
            )

            if not ADMIN_USERNAME:
                st.error("ADMIN_USERNAME is empty in .env. Add it and restart Streamlit.")

            elif not username:
                st.error("Wrong username/Gmail or password.")

            elif username.lower() != ADMIN_USERNAME:
                st.error(
                    f"This account's username is '{username}', but "
                    f"ADMIN_USERNAME in .env is '{ADMIN_USERNAME}'. "
                    "They must match exactly."
                )

            elif not passcode_ok:
                st.error("Wrong admin passcode.")

            else:
                db.record_login(username)

                token = db.create_session(username, days=365)
                cookie_controller.set(
                    "mb_token", token, max_age=365 * 24 * 3600
                )

                st.session_state.current_user = username
                st.session_state.logged_out = False
                load_user_progress(username)
                st.success("Welcome back, Admin!")
                time.sleep(1)
                st.rerun()

    st.stop()

# ---------------- CATEGORY SYSTEM ----------------


categories = {
    "🕵️ Detective & Crime": ["Missing Object", "Secret Identity", "Fictional Crime", "Unsolved Mystery"],
    "💻 Cyber & Technology": ["Online Scam", "Fake Website", "Cyber Safety", "AI Mystery"],
    "🎓 Education & Knowledge": ["Science", "Mathematics", "History", "General Knowledge"],
    "🌍 Social & Society": ["Social Media", "Community Problems", "Environment"],
    "🎮 Fun & Games": ["Riddles", "Logic Puzzles", "Treasure Hunt", "Escape Room"],
    "🎬 Entertainment": ["Movie Mystery", "Music Mystery", "Character Quiz"],
    "🔬 Science & Nature": ["Space", "Animals", "Ocean", "Nature"],
    "🏛️ History": ["Ancient Civilizations", "Lost Treasures", "Historical Secrets"],
    "💼 Career & Business": ["Resume Challenge", "Interview Challenge", "Business Mystery"],
    "💰 Money & Finance": ["Financial Scam", "Budget Challenge", "Shopping Investigation"],
    "❤️ Relationships": ["Friendship", "Trust", "Communication"],
    "🍔 Food & Lifestyle": ["Food Mystery", "Restaurant Mystery", "Daily Life"],
    "✈️ Travel & Adventure": ["Missing Luggage", "Travel Puzzle", "Map Investigation"],
    "🏥 Health & Safety": ["Safety Awareness", "First Aid Quiz", "Health Myths"],
    "🧠 Psychology": ["Memory Challenge", "Human Behaviour", "Observation"],
    "🏡 Everyday Life": ["Household Mystery", "Neighbourhood Puzzle"],
    "🎨 Art & Creativity": ["Painting Mystery", "Creative Puzzle"],
    "👻 Fantasy & Supernatural": ["Haunted House", "Ghost Mystery", "Magical World"]
}


ACTIVITY_TO_TYPE = {
    "MCQ Quiz": "mcq",
    "Picture Challenge": "image",
    "Emoji Scene Quiz": "emoji_scene",
    "Riddle": "riddle",
    "Brain Puzzle": "puzzle",
    "Logic Challenge": "puzzle",
    "Detective Investigation": "detective",
    "True or False": "true_false",
    "Word Scramble": "word_scramble",
    "Find the Difference": "find_difference",
    "Matching Puzzle": "matching",
    "Spot the Odd One Out": "spot_odd",
}

activity_types = list(ACTIVITY_TO_TYPE.keys())


# ---------------- SESSION STATE ----------------


defaults = {
    "hearts": 5,
    "xp": 0,
    "coins": 50,
    "level": 1,
    "correct": 0,
    "wrong": 0,
    "hints_used": 0,
    "last_heart_lost": None,
    "current_case": "",
    "chat_history": [],
    "game_content": "",




     # Interactive Game State
    "game_questions": [],
    "game_index": 0,
    "game_answered": False,
    "game_feedback": "",
    "game_hint_visible": False,
    "game_finished": False,
    "game_category": "",
    "game_topic": "",
    "game_activity": "",
     "game_round": 0,
     "game_difficulty": "Easy",
     "game_cat_level": 1,
     "round_correct": 0,
     "round_wrong": 0,
     "level_result": None
}


for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

def save_current_progress():
    username = st.session_state.get("current_user")

    if not username:
        return

    last_heart = st.session_state.get("last_heart_lost")

    db.save_player_progress(
        username,
        st.session_state.hearts,
        st.session_state.xp,
        st.session_state.coins,
        st.session_state.level,
        st.session_state.correct,
        st.session_state.wrong,
        st.session_state.hints_used,
        last_heart.isoformat() if last_heart else None
    )


# ---------------- LEVELS, RANKS, AVATARS, HELPERS ----------------

LEVELS_PER_CATEGORY = 100
PASS_MARK = 3          # correct answers out of 5 needed to pass a level
HINT_COST = 10         # coins
HEART_COST = 30        # coins


def save_game_state():
    """Saves the current game so it can resume after refresh/restart."""
    username = st.session_state.get("current_user")
    if not username:
        return
    db.save_game_progress(
        username,
        st.session_state.game_questions,
        st.session_state.game_index,
        st.session_state.game_answered,
        st.session_state.game_finished,
        meta={
            "category": st.session_state.game_category,
            "topic": st.session_state.game_topic,
            "activity": st.session_state.game_activity,
            "difficulty": st.session_state.game_difficulty,
            "cat_level": st.session_state.game_cat_level,
            "feedback": st.session_state.game_feedback,
            "hint_visible": st.session_state.game_hint_visible,
            "round_correct": st.session_state.round_correct,
            "round_wrong": st.session_state.round_wrong,
            "round": st.session_state.game_round,
        }
    )


def level_band(level):
    if level <= 33:
        return "Easy"
    if level <= 66:
        return "Medium"
    return "Hard"


def rank_title(level):
    if level >= 30:
        return "👑 Master Detective"
    if level >= 15:
        return "🕵️ Detective"
    if level >= 5:
        return "🔎 Investigator"
    return "🐣 Rookie"


def answer_matches(player_answer, accepted, allow_typos):
    """Exact match, or a small typo for typed answers."""
    player_answer = " ".join(str(player_answer).lower().split())
    for a in accepted:
        a = " ".join(str(a).lower().split())
        if not a:
            continue
        if player_answer == a:
            return True
        if (allow_typos and len(a) >= 4 and
                difflib.SequenceMatcher(None, player_answer, a).ratio() >= 0.85):
            return True
    return False


def avatar_html(username, gender, size=110):
    """Boy for Male, girl for Female, first letter otherwise."""
    if gender == "Male":
        face, bg = "👦", "linear-gradient(135deg,#60a5fa,#22d3ee)"
    elif gender == "Female":
        face, bg = "👧", "linear-gradient(135deg,#f472b6,#c084fc)"
    else:
        letter = next((c for c in (username or "") if c.isalnum()), "?")
        face, bg = escape(letter.upper()), "linear-gradient(135deg,#8e2de2,#ec4899)"
    return (
        f"<div style='width:{size}px;height:{size}px;margin:auto;"
        f"border-radius:50%;background:{bg};display:flex;"
        f"align-items:center;justify-content:center;"
        f"font-size:{int(size * 0.55)}px;font-weight:700;color:#fff;"
        f"border:3px solid #fff;box-shadow:0 0 18px rgba(236,72,153,.7)'>"
        f"{face}</div>"
    )


LEVEL_MAP_HTML = """
<style>
html,body{margin:0;background:transparent;overflow:hidden;
  font-family:Poppins,'Segoe UI',sans-serif;color:#fff}
.wrap{max-width:420px;margin:0 auto;border-radius:22px;overflow:hidden;
  background:linear-gradient(180deg,#2a0f4a 0%,#6b2a8f 45%,#f7a8d0 100%);
  border:2px solid rgba(255,255,255,.55);box-shadow:0 0 24px rgba(236,72,153,.6)}
.head{text-align:center;font-weight:700;font-size:16px;padding:10px 8px 0}
.tip{text-align:center;font-size:11px;opacity:.8;padding:0 0 8px}
svg{display:block;width:100%;height:auto}
.cur{animation:pulse 1.1s ease-in-out infinite alternate;
  transform-box:fill-box;transform-origin:center}
@keyframes pulse{to{transform:scale(1.12)}}
.bob{animation:bob .55s ease-in-out infinite alternate}
@keyframes bob{to{transform:translateY(-6px)}}
.spark{animation:fade .9s ease-out forwards;transform-box:fill-box}
@keyframes fade{to{opacity:0;transform:translateY(-14px) scale(.4)}}
</style>
<div class="wrap">
  <div class="head" id="head"></div>
  <svg id="map" xmlns="http://www.w3.org/2000/svg"></svg>
  <div class="tip">Tap the chick 🐥</div>
</div>
<script>
var D = __DATA__;
var NS = 'http://www.w3.org/2000/svg';
var W = 360, ROW = 64, n = D.levels.length, H = n * ROW + 40;
var svg = document.getElementById('map');
svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
document.getElementById('head').textContent = D.from
  ? '🎉 Level ' + D.from + ' → Level ' + D.current + ' · ' + D.band
  : '📍 Level ' + D.current + ' of ' + D.max + ' · ' + D.band;

function el(tag, attrs, parent) {
  var e = document.createElementNS(NS, tag);
  for (var k in attrs) e.setAttribute(k, attrs[k]);
  (parent || svg).appendChild(e);
  return e;
}

/* ---- colours and glow ---- */
var defs = el('defs', {});
function grad(id, a, b) {
  var g = el('radialGradient', {id: id, cx: '35%', cy: '30%', r: '75%'}, defs);
  el('stop', {offset: '0%', 'stop-color': a}, g);
  el('stop', {offset: '100%', 'stop-color': b}, g);
}
grad('gDone', '#fff3a8', '#f59e0b');
grad('gCur', '#ffd1ec', '#ec4899');
grad('gLock', '#c4b5fd', '#5b3fa8');
var glow = el('filter', {id: 'glow', x: '-60%', y: '-60%', width: '220%', height: '220%'}, defs);
el('feGaussianBlur', {stdDeviation: '4', result: 'b'}, glow);
var mg = el('feMerge', {}, glow);
el('feMergeNode', {'in': 'b'}, mg);
el('feMergeNode', {'in': 'SourceGraphic'}, mg);

/* ---- zigzag positions (same level = same place every time) ---- */
var P = {};
D.levels.forEach(function (lv, i) {
  P[lv] = {x: W / 2 + 110 * Math.sin(lv * 1.15), y: H - 32 - i * ROW};
});

/* ---- side decorations ---- */
var deco = ['🍭', '🌸', '☁️', '⭐', '🍬', '🌈', '🧁'];
for (var k = 0; k < 9; k++) {
  var s = (D.levels[0] * 7 + k * 13) % 97;
  var d = el('text', {
    x: (k % 2 ? W - 22 - (s % 20) : 20 + (s % 20)),
    y: 28 + k * (H - 50) / 9, 'font-size': 14 + (s % 9),
    opacity: .6, 'text-anchor': 'middle'
  });
  d.textContent = deco[(s + k) % deco.length];
}

/* ---- the candy road (smooth curve through every level) ---- */
var pts = D.levels.map(function (lv) { return P[lv]; });
var all = [{x: pts[0].x, y: H + 20}].concat(pts, [{x: pts[n - 1].x, y: -20}]);
var segs = [], dStr = 'M' + all[0].x + ' ' + all[0].y;
for (var i = 0; i < all.length - 1; i++) {
  var a = all[Math.max(0, i - 1)], b = all[i], c = all[i + 1],
      e = all[Math.min(all.length - 1, i + 2)];
  var cp = {c1x: b.x + (c.x - a.x) / 6, c1y: b.y + (c.y - a.y) / 6,
            c2x: c.x - (e.x - b.x) / 6, c2y: c.y - (e.y - b.y) / 6};
  segs.push({b: b, c: c, s: cp});
  dStr += ' C' + cp.c1x + ' ' + cp.c1y + ' ' + cp.c2x + ' ' + cp.c2y + ' ' + c.x + ' ' + c.y;
}
el('path', {d: dStr, fill: 'none', stroke: 'rgba(0,0,0,.2)', 'stroke-width': 24,
            'stroke-linecap': 'round', transform: 'translate(0,4)'});
el('path', {d: dStr, fill: 'none', stroke: '#ffe3f2', 'stroke-width': 20, 'stroke-linecap': 'round'});
el('path', {d: dStr, fill: 'none', stroke: '#ec4899', 'stroke-width': 20,
            'stroke-dasharray': '7 9', opacity: .7});

/* ---- level bubbles ---- */
var nodes = {};
function paint(lv, state) {
  var nd = nodes[lv];
  nd.c.setAttribute('fill', 'url(#' + (state === 'done' ? 'gDone' : state === 'cur' ? 'gCur' : 'gLock') + ')');
  nd.g.setAttribute('class', state === 'cur' ? 'cur' : '');
  if (state === 'cur') nd.c.setAttribute('filter', 'url(#glow)'); else nd.c.removeAttribute('filter');
  nd.lock.textContent = state === 'lock' ? '🔒' : '';
  nd.stars.textContent = state === 'done' ? '⭐⭐⭐' : '';
}
D.levels.forEach(function (lv) {
  var p = P[lv], g = el('g', {});
  el('circle', {cx: p.x, cy: p.y + 4, r: 22, fill: 'rgba(0,0,0,.25)'}, g);
  var c = el('circle', {cx: p.x, cy: p.y, r: 22, stroke: '#fff', 'stroke-width': 3}, g);
  var t = el('text', {x: p.x, y: p.y + 5, 'text-anchor': 'middle', 'font-size': lv >= 100 ? 12 : 15,
                      'font-weight': 700, fill: '#fff'}, g);
  t.textContent = lv;
  var stars = el('text', {x: p.x, y: p.y + 36, 'text-anchor': 'middle', 'font-size': 10}, g);
  var lock = el('text', {x: p.x + 16, y: p.y - 13, 'font-size': 12}, g);
  if (lv === D.max) { var cr = el('text', {x: p.x, y: p.y - 26, 'text-anchor': 'middle', 'font-size': 18}, g); cr.textContent = '👑'; }
  nodes[lv] = {g: g, c: c, stars: stars, lock: lock};
  var state = lv < D.current ? 'done' : (lv === D.current ? 'cur' : 'lock');
  if (D.from && lv === D.current) state = 'lock';      /* unlocks when the chick lands */
  if (D.from && lv === D.from) state = 'cur';
  paint(lv, state);
});

/* ---- chirp sound ---- */
var AC = null;
function chirp(delay) {
  if (!D.sfx) return;
  try {
    AC = AC || new (window.AudioContext || window.webkitAudioContext)();
    if (AC.state === 'suspended') AC.resume();
    var t = AC.currentTime + (delay || 0);
    var o = AC.createOscillator(), g = AC.createGain();
    o.type = 'sine';
    o.frequency.setValueAtTime(2000 + Math.random() * 600, t);
    o.frequency.exponentialRampToValueAtTime(3400, t + .07);
    o.frequency.exponentialRampToValueAtTime(2200, t + .12);
    g.gain.setValueAtTime(.0001, t);
    g.gain.exponentialRampToValueAtTime(.18, t + .01);
    g.gain.exponentialRampToValueAtTime(.0001, t + .13);
    o.connect(g); g.connect(AC.destination);
    o.start(t); o.stop(t + .15);
  } catch (err) {}
}

function sparkle(x, y, sym, size) {
  var sp = el('text', {x: x, y: y, 'text-anchor': 'middle', 'font-size': size || 12, 'class': 'spark'});
  sp.textContent = sym || '✨';
  setTimeout(function () { sp.remove(); }, 950);
}

/* ---- the chick ---- */
var birdG = el('g', {'class': 'bob'});
var bird = el('text', {'text-anchor': 'middle', 'font-size': 32, style: 'cursor:pointer'}, birdG);
bird.textContent = '🐥';
function place(x, y) { bird.setAttribute('x', x); bird.setAttribute('y', y); }
bird.addEventListener('click', function () {
  chirp(0); chirp(.14);
  sparkle(+bird.getAttribute('x'), +bird.getAttribute('y') - 20, '🎵', 14);
});

function cubic(sg, t) {
  var u = 1 - t, s = sg.s, b = sg.b, c = sg.c;
  return {x: u*u*u*b.x + 3*u*u*t*s.c1x + 3*u*t*t*s.c2x + t*t*t*c.x,
          y: u*u*u*b.y + 3*u*u*t*s.c1y + 3*u*t*t*s.c2y + t*t*t*c.y};
}

function land() {
  bird.removeAttribute('transform');
  birdG.setAttribute('class', 'bob');
  paint(D.from, 'done');
  paint(D.current, 'cur');
  var p = P[D.current];
  ['⭐', '✨', '💖', '🌟', '✨', '⭐', '🎉', '✨'].forEach(function (sym, i) {
    var ang = i / 8 * 6.283;
    sparkle(p.x + Math.cos(ang) * 34, p.y + Math.sin(ang) * 34, sym, 14);
  });
  chirp(0); chirp(.15); chirp(.3);
}

if (D.from) {
  var ji = D.levels.indexOf(D.from), ki = D.levels.indexOf(D.current);
  var route = segs.slice(ji + 1, ki + 1);
  var dur = 1700 * route.length, t0 = null, lastFx = 0;
  birdG.setAttribute('class', '');
  place(P[D.from].x, P[D.from].y - 24);
  setTimeout(function () { requestAnimationFrame(fly); }, 600);
  function fly(ts) {
    if (!t0) t0 = ts;
    var f = Math.min(1, (ts - t0) / dur);
    var ez = f < .5 ? 2 * f * f : 1 - Math.pow(-2 * f + 2, 2) / 2;
    var pos = ez * route.length, si = Math.min(route.length - 1, Math.floor(pos)), lt = pos - si;
    if (f >= 1) { si = route.length - 1; lt = 1; }
    var q = cubic(route[si], lt);
    var y = q.y - 24 - Math.sin(lt * Math.PI) * 40;   /* flying arc */
    place(q.x, y);
    bird.setAttribute('transform', 'rotate(' + (Math.sin(ts / 55) * 14) + ' ' + q.x + ' ' + y + ')');
    if (ts - lastFx > 220) { lastFx = ts; chirp(0); sparkle(q.x, y + 8); }
    if (f < 1) requestAnimationFrame(fly); else land();
  }
} else {
  place(P[D.current].x, P[D.current].y - 24);
}
</script>
"""


def level_map(current_level, from_level=None, band=None):
    """Candy-style zigzag level path. A little chick flies from
    from_level to current_level, or sits on the current level."""
    current_level = max(1, min(LEVELS_PER_CATEGORY, int(current_level)))
    start = max(1, min(current_level - 3, LEVELS_PER_CATEGORY - 6))
    levels = list(range(start, min(LEVELS_PER_CATEGORY, start + 6) + 1))

    if from_level not in levels or from_level == current_level:
        from_level = None

    data = {
        "levels": levels,
        "current": current_level,
        "from": from_level,
        "band": band or level_band(current_level),
        "sfx": bool(st.session_state.get("sfx_enabled", True)),
        "max": LEVELS_PER_CATEGORY,
    }
    height = int((len(levels) * 64 + 40) * 420 / 360) + 70
    components.html(
        LEVEL_MAP_HTML.replace("__DATA__", json.dumps(data)),
        height=height
    )


def teddy_walk(old_level, new_level, band):
    """Level-up animation (now the chick on the level map)."""
    level_map(new_level, from_level=old_level, band=band)


# ---------------- HEART REGENERATION ----------------


def update_hearts():
    last_lost = st.session_state.last_heart_lost

    if last_lost is None:
        return

    elapsed = datetime.now() - last_lost


    recovered = int(elapsed.total_seconds() // 1800)


    if recovered > 0:
        st.session_state.hearts = min(
            5, st.session_state.hearts + recovered
        )

        if st.session_state.hearts >= 5:
            st.session_state.last_heart_lost = None
        else:
            st.session_state.last_heart_lost += timedelta(
                minutes=30 * recovered
            )

        save_current_progress()


def lose_heart():
    update_hearts()


    if st.session_state.hearts > 0:
        st.session_state.hearts -= 1


        if st.session_state.last_heart_lost is None:
            st.session_state.last_heart_lost = datetime.now()


def reward_player(correct):
    update_hearts()

    if st.session_state.hearts <= 0:
        st.warning("No hearts remaining. Wait for regeneration.")
        return


    if correct:
        st.session_state.correct += 1
        st.session_state.xp += 20
        st.session_state.coins += 10
        st.session_state.level = st.session_state.xp // 100 + 1
        st.success("Correct! +20 XP and +10 coins.")
    else:
        st.session_state.wrong += 1
        lose_heart()
        st.error("Incorrect! One heart lost.")

    save_current_progress()


# ---------------- EVENTS: NOTIFICATIONS + SOUND + SPARKLES ----------------

def queue_event(name):
    """Remember an event; it is shown at the end of the page run."""
    events = st.session_state.get("pending_events", [])
    events.append(name)
    st.session_state.pending_events = events


def show_pending_events():
    events = st.session_state.get("pending_events", [])

    if not events:
        return

    st.session_state.pending_events = []

    sfx = bool(st.session_state.get("sfx_enabled", True))

    for event in events:

        if event == "heart_lost":
            hearts = st.session_state.hearts

            if hearts <= 0:
                message = "💔 Aww! No hearts left. A new heart comes in 30 minutes."
            elif hearts == 1:
                message = "💔 Aww! You lost a heart. Only 1 heart left!"
            else:
                message = f"💔 Aww! You lost a heart. {hearts} hearts left."

            st.toast(message, icon="💔")

        elif event == "level_up":
            message = f"🎉 Level Up! You reached Level {st.session_state.level}!"
            st.toast(message, icon="🎉")

        elif event == "quest_complete":
            message = "🏆 Investigation complete! Amazing work, detective!"
            st.toast(message, icon="🏆")

        else:
            continue

        components.html(
            "<script>/*" + str(time.time()) + "*/"
            "var type = " + json.dumps(event) + ";"
            "var msg = " + json.dumps(message) + ";"
            "var sfx = " + json.dumps(sfx) + ";"
            "var tries = 0;"
            "(function wait(){"
            "var P = window.parent;"
            "if (P.mbFx) { P.mbFx(type, msg, sfx); }"
            "else if (tries++ < 30) { setTimeout(wait, 150); }"
            "})();"
            "</script>",
            height=0
        )

# ---------------- AI GENERATION ----------------


def generate_content(instructions):
    response = llm.invoke(instructions)


    if isinstance(response.content, str):
        return response.content


    if isinstance(response.content, list):
        return "\n".join(
            item.get("text", str(item))
            if isinstance(item, dict) else str(item)
            for item in response.content
        )


    return str(response.content)


def parse_game_questions(content):
    """Convert Gemini JSON response into validated questions."""

    content = content.strip()

    # Remove Markdown code fences
    content = re.sub(r"^```(?:json)?\s*", "", content)
    content = re.sub(r"\s*```$", "", content)

    # Extract JSON
    start = content.find("{")
    end = content.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("AI did not return valid JSON.")

    data = json.loads(content[start:end + 1])
    questions = data.get("questions", [])

    if len(questions) != 5:
        raise ValueError("AI must generate exactly five questions.")

    allowed_types = [
        "mcq",
        "image",
        "riddle",
        "puzzle",
        "text",
        "true_false",
        "word_scramble",
        "find_difference",
        "matching",
        "spot_odd",
        "detective",
        "emoji_scene"
    ]

    for q in questions:

        q.setdefault("title", "Detective Challenge")
        q.setdefault("options", [])
        q.setdefault("image_search", "")
        q.setdefault("accepted_answers", [])

        required = [
            "title",
            "question_type",
            "question",
            "correct_answer",
            "hint",
            "explanation"
        ]

        for field in required:
            if not q.get(field):
                raise ValueError(
                    f"Question is missing: {field}"
                )

        if q["question_type"] not in allowed_types:
            raise ValueError(
                f"Unsupported question type: {q['question_type']}"
            )

        if q["question_type"] in [
            "mcq", "spot_odd", "true_false",
            "image", "emoji_scene", "find_difference"
        ]:


            if len(q["options"]) < 2:
                raise ValueError(
                    f"{q['question_type']} must have answer options."
                )

            if q["correct_answer"] not in q["options"]:
                raise ValueError(
                    "Correct answer must match one of the options."
                )

    return questions



# @st.cache_data(ttl=3600, show_spinner=False)
# def get_online_image(search_query):
def get_online_image(search_query):

    if not search_query or not search_query.strip():
        return None

    headers = {
        "User-Agent": "MysteryBoxAI/1.0 (Educational application)"
    }

    try:
        # STEP 1: Search Wikimedia Commons
        search_response = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": f"filetype:bitmap {search_query}",
                "srnamespace": 6,
                "srlimit": 15,
                "format": "json"
            },
            headers=headers,
            timeout=20
        )

        search_response.raise_for_status()

        search_results = search_response.json().get(
            "query", {}
        ).get("search", [])

        if not search_results:
            return None

        # STEP 2: Get image information
        page_ids = [
            str(item["pageid"])
            for item in search_results
        ]

        image_response = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "pageids": "|".join(page_ids),
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "iiurlwidth": 1000,
                "format": "json"
            },
            headers=headers,
            timeout=20
        )

        image_response.raise_for_status()

        pages = image_response.json().get(
            "query", {}
        ).get("pages", {})

        # STEP 3: Try available images
        for page in pages.values():

            image_info = page.get("imageinfo", [])

            if not image_info:
                continue

            info = image_info[0]

            image_url = (
                info.get("thumburl")
                or info.get("url")
            )

            if not image_url:
                continue

            # Skip unsupported image formats
            if image_url.lower().endswith(
                (".svg", ".svg.png")
            ):
                continue

            try:
                download_response = requests.get(
                    image_url,
                    headers=headers,
                    timeout=20
                )

                download_response.raise_for_status()

                content_type = download_response.headers.get(
                    "Content-Type", ""
                ).lower()

                if not content_type.startswith("image/"):
                    continue

                if not download_response.content:
                    continue

                metadata = info.get(
                    "extmetadata", {}
                )

                artist = metadata.get(
                    "Artist", {}
                ).get("value", "Unknown")

                license_name = metadata.get(
                    "LicenseShortName", {}
                ).get("value", "Check original source")

                return {
                    "bytes": download_response.content,
                    "title": page.get(
                        "title", "Mystery Image"
                    ),
                    "artist": unescape(
                        re.sub("<[^>]+>", "", artist)
                    ),
                    "license": license_name,
                    "source": image_url
                }

            except requests.RequestException:
                continue

    except (
        requests.RequestException,
        ValueError,
        KeyError
    ):
        return None

    return None

def fetch_openverse_image(search_query):
    """Second photo source (free, no key needed)."""
    headers = {
        "User-Agent": "MysteryBoxAI/1.0 (Educational application)"
    }

    try:
        response = requests.get(
            "https://api.openverse.org/v1/images/",
            params={"q": search_query, "page_size": 10},
            headers=headers,
            timeout=10
        )
        response.raise_for_status()

        for item in response.json().get("results", []):

            image_url = item.get("thumbnail") or item.get("url")

            if not image_url:
                continue

            try:
                download = requests.get(
                    image_url, headers=headers, timeout=10
                )
                download.raise_for_status()

                content_type = download.headers.get(
                    "Content-Type", ""
                ).lower()

                if not content_type.startswith("image/"):
                    continue

                if not download.content:
                    continue

                return {
                    "bytes": download.content,
                    "title": item.get("title") or "Mystery Image",
                    "artist": item.get("creator") or "Unknown",
                    "license": str(item.get("license", "Unknown")).upper(),
                    "source": item.get("foreign_landing_url") or image_url
                }

            except requests.RequestException:
                continue

    except (requests.RequestException, ValueError, KeyError):
        return None

    return None


def find_image(search_query):
    """Try Wikimedia, then Openverse, with shorter searches."""
    words = search_query.split()

    attempts = [search_query]

    if len(words) > 2:
        attempts.append(" ".join(words[:2]))

    if len(words) > 1:
        attempts.append(words[0])

    for attempt in attempts:
        result = get_online_image(attempt) or fetch_openverse_image(attempt)

        if result:
            return result

    return None

def show_emoji_card(text, label=""):
    """Show an emoji picture in a big styled card."""
    if not text or not str(text).strip():
        return
    if label:
        st.markdown(f"<div class='emoji-label'>{label}</div>",
                    unsafe_allow_html=True)
    safe = escape(str(text)).replace("\n", "<br>")
    st.markdown(f"<div class='emoji-card'>{safe}</div>",
                unsafe_allow_html=True)



@st.cache_resource(show_spinner=False)
def load_music_bytes(path):
    """Reads the 8 MB music file once, instead of on every click."""
    with open(path, "rb") as f:
        return f.read()


def star_text(n):
    n = max(0, min(5, int(n)))
    return "⭐" * n + "☆" * (5 - n)


st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700&display=swap');

/* ---------- BACKGROUND ---------- */
.stApp {
    font-family: 'Poppins', sans-serif;
    background: linear-gradient(-45deg, #1a0b3b, #3b1466, #0f3a5f, #2a0f4a, #12304f);
    background-size: 400% 400%;
    animation: bgFlow 18s ease infinite;
    color: #ffffff;
}
@keyframes bgFlow {
    0%   { background-position: 0% 50%; }
    50%  { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

/* twinkling stars */
.stApp::before {
    content: "";
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    background-image:
        radial-gradient(2px 2px at 20% 30%, #fff, transparent),
        radial-gradient(2px 2px at 70% 20%, #ffd9fb, transparent),
        radial-gradient(1.5px 1.5px at 40% 70%, #bff3ff, transparent),
        radial-gradient(2px 2px at 85% 65%, #fff, transparent),
        radial-gradient(1.5px 1.5px at 10% 85%, #ffe9a8, transparent),
        radial-gradient(1.5px 1.5px at 60% 90%, #fff, transparent);
    background-size: 600px 600px;
    animation: twinkle 4s ease-in-out infinite alternate;
}
@keyframes twinkle { from { opacity: .35; } to { opacity: 1; } }

/* moving glitter dust */
.stApp::after {
    content: "";
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    opacity: .55;
    background-image:
        radial-gradient(1.5px 1.5px at 12% 22%, #fff, transparent),
        radial-gradient(1px 1px at 33% 64%, #ffe9a8, transparent),
        radial-gradient(1.5px 1.5px at 55% 12%, #ffd9fb, transparent),
        radial-gradient(1px 1px at 78% 48%, #bff3ff, transparent),
        radial-gradient(1.5px 1.5px at 90% 82%, #fff, transparent),
        radial-gradient(1px 1px at 22% 90%, #c4b5fd, transparent),
        radial-gradient(1px 1px at 66% 78%, #fff, transparent);
    background-size: 420px 420px;
    animation: glitterShift 10s linear infinite, twinkle 2.5s ease-in-out infinite alternate;
}
@keyframes glitterShift {
    from { background-position: 0 0; }
    to   { background-position: 420px 420px; }
}

header[data-testid="stHeader"] { background: transparent; }

/* ---------- CLEAR WHITE TEXT EVERYWHERE ---------- */
.stApp, .stApp p, .stApp li, .stApp label, .stApp span,
div[data-testid="stMarkdownContainer"],
div[data-testid="stMarkdownContainer"] * {
    color: #ffffff;
}
h1, h2, h3, h4, h5 {
    font-family: 'Poppins', sans-serif;
    color: #ffffff !important;
    text-shadow: 0 0 12px rgba(255, 150, 240, .8), 0 0 26px rgba(168, 85, 247, .6);
    animation: glowPulse 3s ease-in-out infinite alternate;
}
@keyframes glowPulse {
    from { text-shadow: 0 0 10px rgba(255, 150, 240, .6), 0 0 20px rgba(168, 85, 247, .4); }
    to   { text-shadow: 0 0 18px rgba(255, 190, 250, 1), 0 0 36px rgba(34, 211, 238, .7); }
}
a { color: #8ae6ff !important; }
hr { border-color: rgba(255, 255, 255, .25); }
div[data-testid="stCaptionContainer"],
div[data-testid="stCaptionContainer"] * { color: #e6dbff !important; }
div[data-testid="stSpinner"] * { color: #ffffff !important; }
div[data-testid="stProgress"] * { color: #ffffff !important; }

/* ---------- GLASS SIDEBAR ---------- */
section[data-testid="stSidebar"] {
    background: transparent;
    border-right: 1px solid rgba(255, 255, 255, .22);
}
section[data-testid="stSidebar"] > div:first-child {
    background: rgba(20, 10, 55, .55);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
}
section[data-testid="stSidebar"] * { color: #ffffff; }

/* ---------- MAGIC NAVIGATION ---------- */
section[data-testid="stSidebar"] div[role="radiogroup"] > label {
    position: relative;
    overflow: hidden;
    background: rgba(255, 255, 255, .07);
    border: 1px solid rgba(255, 255, 255, .18);
    border-radius: 14px;
    padding: 10px 14px;
    margin-bottom: 8px;
    transition: all .3s ease;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
    transform: translateX(8px);
    background: linear-gradient(90deg, rgba(236, 72, 153, .5), rgba(34, 211, 238, .4));
    box-shadow: 0 0 22px rgba(236, 72, 153, .7);
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover::after {
    content: "✨";
    position: absolute;
    right: 12px;
    top: 50%;
    transform: translateY(-50%);
    animation: pop .6s ease-in-out infinite alternate;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
    background: linear-gradient(90deg, rgba(168, 85, 247, .65), rgba(236, 72, 153, .55));
    border-color: #ff9de6;
    box-shadow: 0 0 24px rgba(168, 85, 247, .8);
}
@keyframes pop {
    from { transform: translateY(-50%) scale(.7); opacity: .5; }
    to   { transform: translateY(-50%) scale(1.3); opacity: 1; }
}

/* ---------- GLITTER BUTTONS ---------- */
div.stButton > button,
div.stDownloadButton > button {
    position: relative;
    overflow: hidden;
    background:
        radial-gradient(circle at 20% 30%, rgba(255,255,255,.9) 0 1px, transparent 2px),
        radial-gradient(circle at 70% 65%, rgba(255,255,255,.8) 0 1px, transparent 2px),
        radial-gradient(circle at 45% 80%, rgba(255,233,168,.9) 0 1px, transparent 2px),
        linear-gradient(90deg, #8e2de2, #ec4899, #22d3ee);
    background-size: 38px 38px, 52px 52px, 44px 44px, 200% 100%;
    background-position: 0 0, 0 0, 0 0, 0% 0;
    color: #ffffff;
    font-weight: 600;
    letter-spacing: .5px;
    border: 1px solid rgba(255, 255, 255, .5);
    border-radius: 14px;
    box-shadow: 0 4px 20px rgba(168, 85, 247, .5);
    transition: all .35s ease;
}
div.stButton > button p,
div.stDownloadButton > button p { color: #ffffff !important; }
div.stButton > button:hover,
div.stDownloadButton > button:hover {
    background-position: 19px 19px, -26px 14px, 22px -22px, 100% 0;
    transform: translateY(-3px) scale(1.02);
    box-shadow: 0 0 28px rgba(236, 72, 153, .9), 0 0 54px rgba(34, 211, 238, .5);
    border-color: #ffffff;
}
div.stButton > button:active,
div.stDownloadButton > button:active { transform: scale(.95); }
div.stButton > button::after,
div.stDownloadButton > button::after {
    content: "";
    position: absolute;
    top: 0;
    left: -120%;
    width: 60%;
    height: 100%;
    background: linear-gradient(120deg, transparent, rgba(255, 255, 255, .6), transparent);
    transform: skewX(-20deg);
}
div.stButton > button:hover::after,
div.stDownloadButton > button:hover::after {
    left: 140%;
    transition: left .8s ease;
}

/* ---------- INPUTS (dark glass, white text) ---------- */
div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div,
div[data-baseweb="textarea"] > div {
    background: rgba(20, 10, 55, .7) !important;
    border: 1px solid rgba(255, 255, 255, .3) !important;
    border-radius: 12px !important;
    transition: all .3s ease;
}
div[data-baseweb="select"] > div:hover,
div[data-baseweb="input"] > div:hover,
div[data-baseweb="textarea"] > div:hover {
    border-color: #ff9de6 !important;
    box-shadow: 0 0 16px rgba(255, 157, 230, .55);
}
div[data-baseweb="select"] *,
div[data-baseweb="input"] input,
div[data-baseweb="textarea"] textarea,
input, textarea {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}
input::placeholder, textarea::placeholder {
    color: #d3c4fa !important;
    -webkit-text-fill-color: #d3c4fa !important;
    opacity: 1;
}
div[data-baseweb="select"] svg { fill: #ffffff !important; }

/* dropdown menu list */
div[data-baseweb="popover"],
div[data-baseweb="popover"] > div,
div[data-baseweb="menu"],
ul[role="listbox"] {
    background: #2a1259 !important;
    border: 1px solid rgba(255, 157, 230, .45);
    border-radius: 12px;
}
li[role="option"],
li[role="option"] * { color: #ffffff !important; }
li[role="option"]:hover,
li[role="option"][aria-selected="true"] {
    background: rgba(236, 72, 153, .4) !important;
}

/* ---------- ALERTS, METRICS, EXPANDERS ---------- */
div[data-testid="stAlert"] {
    background: rgba(25, 12, 60, .8) !important;
    border: 1px solid rgba(255, 157, 230, .5) !important;
    border-radius: 16px;
    backdrop-filter: blur(12px);
}
div[data-testid="stAlert"] * { color: #ffffff !important; }

div[data-testid="stMetric"],
div[data-testid="stExpander"] {
    background: rgba(25, 12, 60, .6);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(255, 255, 255, .25);
    border-radius: 16px;
    padding: 15px;
    transition: all .3s ease;
}
div[data-testid="stMetric"] *,
div[data-testid="stExpander"] * { color: #ffffff !important; }
div[data-testid="stMetric"]:hover {
    transform: translateY(-5px);
    box-shadow: 0 0 28px rgba(168, 85, 247, .7);
}

/* ---------- CHAT ---------- */
div[data-testid="stChatMessage"] {
    background: rgba(25, 12, 60, .6);
    border: 1px solid rgba(255, 255, 255, .22);
    border-radius: 16px;
}
div[data-testid="stChatInput"] > div {
    background: rgba(25, 12, 60, .85) !important;
    border-radius: 14px;
}
div[data-testid="stBottom"] > div,
div[data-testid="stBottomBlockContainer"] { background: transparent !important; }

/* ---------- HOME HERO ---------- */
.hero-glass {
    position: relative;
    overflow: hidden;
    background: rgba(25, 12, 60, .5);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255, 255, 255, .3);
    border-radius: 24px;
    padding: 35px;
    text-align: center;
    box-shadow: 0 8px 40px rgba(168, 85, 247, .5), inset 0 0 30px rgba(255, 255, 255, .06);
    animation: floaty 5s ease-in-out infinite;
}
.hero-glass::after {
    content: "";
    position: absolute;
    top: 0;
    left: -150%;
    width: 60%;
    height: 100%;
    background: linear-gradient(120deg, transparent, rgba(255, 255, 255, .35), transparent);
    transform: skewX(-20deg);
    animation: sweep 5s ease-in-out infinite;
}
@keyframes sweep {
    0%   { left: -150%; }
    60%, 100% { left: 180%; }
}
@keyframes floaty {
    0%, 100% { transform: translateY(0); }
    50%      { transform: translateY(-8px); }
}

/* ---------- GAME VISUALS ---------- */
.emoji-card {
    background: rgba(25, 12, 60, .6);
    backdrop-filter: blur(14px);
    border: 2px solid rgba(255, 157, 230, .6);
    border-radius: 20px;
    padding: 24px;
    text-align: center;
    font-size: 46px;
    line-height: 1.5;
    letter-spacing: 8px;
    box-shadow: 0 0 30px rgba(168, 85, 247, .6);
    margin: 10px 0 18px 0;
}
.emoji-label {
    color: #ffd1f7;
    font-weight: bold;
    text-align: center;
}
div[role="radiogroup"] > label {
    background: rgba(25, 12, 60, .55);
    border: 1px solid rgba(255, 255, 255, .28);
    border-radius: 12px;
    padding: 10px 14px;
    margin-bottom: 8px;
    transition: all .25s ease;
}

div[role="radiogroup"] > label:hover {
    background: rgba(236, 72, 153, .35);
    box-shadow: 0 0 16px rgba(236, 72, 153, .6);
}

/* ---------- REVIEWS ---------- */
.review-card {
    background: rgba(25, 12, 60, .6);
    border: 1px solid rgba(255, 157, 230, .4);
    border-radius: 16px;
    padding: 14px 18px;
    margin: 10px 0 6px 0;
}
.review-head {
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 6px;
    font-size: 16px;
}
.review-text { margin-top: 8px; line-height: 1.5; word-wrap: break-word; }
.review-date { margin-top: 8px; font-size: 12px; color: #d3c4fa !important; }

/* ---------- PHONES / TOUCH SCREENS: switch off heavy effects ---------- */
@media (max-width: 768px), (pointer: coarse) {
    .stApp, .stApp::before,
    h1, h2, h3, h4, h5,
    .hero-glass, .hero-glass::after {
        animation: none !important;
    }
    .stApp::after { display: none !important; }
    *, *::before, *::after {
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
    }
}
</style>


""", unsafe_allow_html=True)


# ---------------- MAGIC POINTER EFFECTS ----------------

MAGIC_JS = """
(function () {
  if (document.getElementById('mb-fx-style')) return;
  if (window.matchMedia && window.matchMedia('(pointer: coarse)').matches) return;

  var style = document.createElement('style');
  style.id = 'mb-fx-style';
  style.textContent = `
    @media (pointer: fine) { html, body, body * { cursor: none !important; } }
    html.mb-pointer-off,
html.mb-pointer-off * {
    cursor: auto !important;
}

html.mb-pointer-off .mb-star,
html.mb-pointer-off .mb-ring {
    display: none !important;
}
    .mb-canvas { position: fixed; left: 0; top: 0; pointer-events: none; }
    .mb-star {
      position: fixed; pointer-events: none; z-index: 1000000;
      font-size: 22px; line-height: 1; color: #fff;
      text-shadow: 0 0 8px #ff9de6, 0 0 16px #8ae6ff, 0 0 26px #c4b5fd;
      animation: mbspin 3s linear infinite;
    }
    @keyframes mbspin {
      0%   { transform: translate(-50%, -50%) rotate(0deg) scale(1); }
      50%  { transform: translate(-50%, -50%) rotate(180deg) scale(1.3); }
      100% { transform: translate(-50%, -50%) rotate(360deg) scale(1); }
    }
    .mb-ring {
      position: fixed; width: 38px; height: 38px; border-radius: 50%;
      border: 2px solid rgba(255, 157, 230, .85); pointer-events: none;
      z-index: 999999; transform: translate(-50%, -50%);
      transition: width .2s, height .2s, background .2s, left .09s ease-out, top .09s ease-out;
    }
    .mb-ring.mb-hot { width: 60px; height: 60px; background: rgba(255, 157, 230, .2); border-color: #8ae6ff; }
    .mb-ring.mb-click { width: 24px; height: 24px; }
    .mb-ripple {
      position: fixed; width: 20px; height: 20px; border-radius: 50%;
      border: 2px solid #ff9de6; pointer-events: none; z-index: 999997;
      box-shadow: 0 0 14px #8ae6ff;
      transform: translate(-50%, -50%) scale(1);
      animation: mbripple .8s ease-out forwards;
    }
    @keyframes mbripple {
      to { transform: translate(-50%, -50%) scale(9); opacity: 0; }
    }
    .mb-spark {
      position: fixed; pointer-events: none; z-index: 999998;
      transform: translate(-50%, -50%);
      animation: mbfade .9s ease-out forwards;
    }
    @keyframes mbfade {
      0%   { opacity: 1; transform: translate(-50%, -50%) scale(1); }
      100% { opacity: 0; transform: translate(calc(-50% + var(--dx)), calc(-50% + var(--dy))) scale(.2) rotate(200deg); }
    }
  `;
  document.head.appendChild(style);

  var colors = ['#ff9de6', '#8ae6ff', '#ffe9a8', '#c4b5fd', '#ffffff'];
  var symbols = ['✦', '✧', '✨', '★', '·'];

  /* ---- canvases: falling glitter + rainbow comet trail ---- */
  var gc = document.createElement('canvas');
  gc.className = 'mb-canvas';
  gc.style.zIndex = '1';
  var tc = document.createElement('canvas');
  tc.className = 'mb-canvas';
  tc.style.zIndex = '999996';
  document.body.appendChild(gc);
  document.body.appendChild(tc);
  var gx = gc.getContext('2d');
  var tx = tc.getContext('2d');
  var W = 0, H = 0;

  function resize() {
    W = gc.width = tc.width = window.innerWidth;
    H = gc.height = tc.height = window.innerHeight;
  }
  resize();
  window.addEventListener('resize', resize);

  function sparkle(ctx, x, y, R, r) {
    ctx.beginPath();
    for (var i = 0; i < 8; i++) {
      var ang = i * Math.PI / 4;
      var rad = (i % 2 === 0) ? R : r;
      ctx.lineTo(x + Math.cos(ang) * rad, y + Math.sin(ang) * rad);
    }
    ctx.closePath();
    ctx.fill();
  }

  var flakes = [];
  for (var i = 0; i < 70; i++) {
    flakes.push({
      x: Math.random() * W,
      y: Math.random() * H,
      r: 1 + Math.random() * 2.2,
      vy: 0.15 + Math.random() * 0.5,
      vx: (Math.random() - 0.5) * 0.3,
      t: Math.random() * 6.28,
      s: 0.02 + Math.random() * 0.05,
      c: colors[Math.floor(Math.random() * colors.length)]
    });
  }

  var pts = [];

    function loop() {
    if (document.documentElement.classList.contains('mb-pointer-off')) {
      gx.clearRect(0, 0, W, H);
      tx.clearRect(0, 0, W, H);
      setTimeout(function () { requestAnimationFrame(loop); }, 500);
      return;
    }
    gx.clearRect(0, 0, W, H);


    for (var k = 0; k < flakes.length; k++) {
      var p = flakes[k];
      p.y += p.vy;
      p.x += p.vx + Math.sin(p.t) * 0.2;
      p.t += p.s;
      if (p.y > H + 6) { p.y = -6; p.x = Math.random() * W; }
      gx.globalAlpha = 0.3 + 0.7 * Math.abs(Math.sin(p.t * 3));
      gx.fillStyle = p.c;
      gx.shadowColor = p.c;
      gx.shadowBlur = 8;
      sparkle(gx, p.x, p.y, p.r * 2.4, p.r * 0.6);
    }
    gx.globalAlpha = 1;

    tx.clearRect(0, 0, W, H);
    for (var j = pts.length - 1; j >= 0; j--) {
      var q = pts[j];
      q.life -= 0.035;
      if (q.life <= 0) { pts.splice(j, 1); continue; }
      var hue = (Date.now() / 5 + j * 8) % 360;
      tx.beginPath();
      tx.fillStyle = 'hsla(' + hue + ',100%,70%,' + (q.life * 0.7) + ')';
      tx.shadowColor = 'hsl(' + hue + ',100%,70%)';
      tx.shadowBlur = 12;
      tx.arc(q.x, q.y, q.life * 9, 0, 6.2832);
      tx.fill();
    }
    requestAnimationFrame(loop);
  }
  loop();

  /* ---- cursor: spinning star + ring ---- */
  var star = document.createElement('div');
  star.className = 'mb-star';
  star.textContent = '✦';
  var ring = document.createElement('div');
  ring.className = 'mb-ring';
  document.body.appendChild(star);
  document.body.appendChild(ring);

  var last = 0;

  function spark(x, y, burst) {
    var s = document.createElement('span');
    s.className = 'mb-spark';
    s.textContent = symbols[Math.floor(Math.random() * symbols.length)];
    var c = colors[Math.floor(Math.random() * colors.length)];
    s.style.color = c;
    s.style.textShadow = '0 0 8px ' + c;
    s.style.left = x + 'px';
    s.style.top = y + 'px';
    s.style.fontSize = (10 + Math.random() * 14) + 'px';
    var spread = burst ? 100 : 30;
    s.style.setProperty('--dx', ((Math.random() - 0.5) * spread * 2) + 'px');
    s.style.setProperty('--dy', ((Math.random() * spread) + (burst ? -spread / 2 : 10)) + 'px');
    document.body.appendChild(s);
    setTimeout(function () { s.remove(); }, 900);
  }

  document.addEventListener('mousemove', function (e) {
    star.style.left = e.clientX + 'px';
    star.style.top = e.clientY + 'px';
    ring.style.left = e.clientX + 'px';
    ring.style.top = e.clientY + 'px';
    pts.push({ x: e.clientX, y: e.clientY, life: 1 });
    if (pts.length > 40) pts.shift();
    var now = Date.now();
    if (now - last > 45) { last = now; spark(e.clientX, e.clientY, false); }
  });

  document.addEventListener('mouseover', function (e) {
    var hot = e.target.closest && e.target.closest(
      'button, a, label, [role="button"], [data-baseweb="select"], input'
    );
    ring.classList.toggle('mb-hot', !!hot);
  });

  document.addEventListener('mousedown', function (e) {
    for (var n = 0; n < 22; n++) spark(e.clientX, e.clientY, true);
    var rp = document.createElement('div');
    rp.className = 'mb-ripple';
    rp.style.left = e.clientX + 'px';
    rp.style.top = e.clientY + 'px';
    document.body.appendChild(rp);
    setTimeout(function () { rp.remove(); }, 800);
    ring.classList.add('mb-click');
    setTimeout(function () { ring.classList.remove('mb-click'); }, 200);
  });
})();
"""


 # ---------------- SIDEBAR ----------------


update_hearts()


with st.sidebar:
    st.markdown("# 🕵️ MysteryBox AI")
    st.caption("THE DIGITAL DETECTIVE AGENCY")

    st.markdown(
        "<style>section[data-testid='stSidebar'] img "
        "{border-radius:50%; object-fit:cover;}</style>",
        unsafe_allow_html=True
    )

    if "profile_pic" not in st.session_state:
        me = db.get_player_details(st.session_state.current_user) or {}
        st.session_state.profile_pic = me.get("profile_pic")
        st.session_state.gender = me.get("gender") or "Not mentioned"
        st.session_state.gender_asked = me.get("gender_asked", 0)

    shown = False
    if st.session_state.profile_pic:
        try:
            Image.open(BytesIO(st.session_state.profile_pic)).verify()
            st.image(st.session_state.profile_pic, width=110)
            shown = True
        except Exception:
            st.session_state.profile_pic = None   # broken picture: use avatar

    if not shown:
        st.markdown(
            avatar_html(st.session_state.current_user,
                        st.session_state.get("gender", "Not mentioned")),
            unsafe_allow_html=True
        )

    st.markdown(f"**{st.session_state.current_user}**")
    st.caption(f"🎖️ {rank_title(st.session_state.level)}")

    with st.expander("⚙️ Profile"):
        uploaded = st.file_uploader(
            "Profile picture", type=["png", "jpg", "jpeg"], key="pfp_upload"
        )

        if uploaded and st.button("💾 Save picture"):
            img = Image.open(uploaded).convert("RGB")
            img = ImageOps.fit(img, (256, 256))
            buf = BytesIO()
            img.save(buf, format="JPEG", quality=85)
            db.update_profile_picture(
                st.session_state.current_user, buf.getvalue()
            )
            st.session_state.profile_pic = buf.getvalue()
            st.rerun()

        gender_options = ["Male", "Female", "Not mentioned"]
        current_gender = st.session_state.get("gender", "Not mentioned")
        chosen_gender = st.selectbox(
            "Gender (for default avatar)", gender_options,
            index=gender_options.index(current_gender)
            if current_gender in gender_options else 2,
            key="gender_choice"
        )
        if st.button("💾 Save gender"):
            db.set_gender(st.session_state.current_user, chosen_gender)
            st.session_state.gender = chosen_gender
            st.session_state.gender_asked = 1
            st.rerun()

        if st.session_state.profile_pic and st.button("🧹 Remove photo"):
            db.update_profile_picture(st.session_state.current_user, None)
            st.session_state.profile_pic = None
            st.rerun()

        if st.button("🚪 Logout", use_container_width=True):

            db.record_logout(st.session_state.current_user)

            db.delete_session(cookie_controller.get("mb_token"))

            try:
                cookie_controller.remove("mb_token")
            except Exception:
                pass

            used_google = google_user_email() is not None

            for key in list(st.session_state.keys()):
                del st.session_state[key]

            st.session_state.logged_out = True
            time.sleep(1)

            if used_google:
                st.logout()
            else:
                st.rerun()


    st.divider()

    # ---------- BACKGROUND MUSIC SETTINGS ----------

    st.markdown("### 🎵 Detective Music Studio")

    music_enabled = st.toggle(
        "🔊 Background Music ON/OFF",
        value=True,
        key="music_enabled"
    )

    music_source = st.radio(
        "Choose Music Source",
        ["Default Music", "Online Music URL"],
        key="music_source"
    )

    if music_enabled:

        if music_source == "Default Music":

            audio_path = (
                Path(__file__).resolve().parent
                / "Audio_file.mp3"
            )

            if audio_path.is_file():
                st.audio(
                    load_music_bytes(str(audio_path)),
                    format="audio/mp3",
                    loop=True,
                    autoplay=True
                )
            else:
                st.warning("Default music file not found.")

        else:

            music_url = st.text_input(
                "Paste Direct Audio URL",
                placeholder="https://example.com/music.mp3",
                key="music_url"
            )

            if music_url:

                url = music_url.strip()

                if "youtube.com" in url or "youtu.be" in url:
                    st.video(url, loop=True)

                elif "open.spotify.com" in url:
                    embed = re.sub(
                        r"open\.spotify\.com/(intl-[a-z]+/)?(?!embed/)",
                        "open.spotify.com/embed/",
                        url,
                        count=1
                    )
                    components.iframe(embed, height=152)

                elif url.startswith(("https://", "http://")):
                    st.audio(url, loop=True, autoplay=True)

                else:
                    st.warning("Please enter a valid URL.")


    else:
        st.caption("🔇 Background music is OFF")

    st.divider()


    st.markdown("### 🔊 Sound Controls")

    sfx_enabled = st.toggle(
        "🔔 Sound Effects ON/OFF",
        value=True,
        key="sfx_enabled"
    )

    master_volume = st.slider(
        "🔉 Volume",
        0, 100, 60,
        key="master_volume"
    )

    st.divider()

    magic_pointer_enabled = st.toggle(
        "✨ Magic Pointer ON/OFF",
        value=True,
        key="magic_pointer_enabled"
    )



    st.divider()

    menu_items = [
        "🏠 Home",
        "📁 Mystery Cases",
        "🎮 Game Zone",
        "💬 Detective Chat",
        "🏆 My Dashboard",
        "📜 My History",
        "🏅 Leaderboard",
        "⭐ Ratings & Reviews"
    ]

    is_admin = (
        bool(ADMIN_USERNAME)
        and st.session_state.current_user.lower() == ADMIN_USERNAME
    )

    if is_admin:
        menu_items.append("🛡️ Admin Panel")


    saved_page = st.query_params.get("page")
    start_index = menu_items.index(saved_page) if saved_page in menu_items else 0

    page = st.radio("INVESTIGATION MENU", menu_items, index=start_index)
    st.query_params["page"] = page



# ---------- APPLY MAGIC POINTER SETTINGS ----------

components.html(
    "<script>"
    "var d = window.parent.document;"
    f"d.documentElement.classList.toggle("
    "'mb-pointer-off', "
    f"{str(not magic_pointer_enabled).lower()}"
    ");"
    "if (!d.getElementById('mb-fx')) {"
    "  var code = " + json.dumps(MAGIC_JS) + ";"
    "  var s = d.createElement('script');"
    "  s.id = 'mb-fx';"
    "  s.textContent = code;"
    "  d.body.appendChild(s);"
    "}"
    "</script>",
    height=0
)


# ---------------- SOUND + SPARKLE EFFECTS ----------------

FX_JS = """
(function () {
  var P = window.parent;
  var d = P.document;

  P.__mbVol = cfg.volume;

  /* volume for the background music (all <audio> tags) */
  function applyVolume() {
    var list = d.querySelectorAll('audio');
    for (var i = 0; i < list.length; i++) {
      var a = list[i];
      if (a.getAttribute('data-mbvol') !== String(P.__mbVol)) {
        a.volume = P.__mbVol;
        a.setAttribute('data-mbvol', String(P.__mbVol));
      }
    }
  }
  applyVolume();

  if (!P.__mbVolTimer) {
    P.__mbVolTimer = setInterval(applyVolume, 700);
  }

  if (P.mbFx) return;

  var style = d.createElement('style');
  style.id = 'mb-fx2-style';
  style.textContent = `
    .mb-banner {
      position: fixed; top: 24px; left: 50%;
      transform: translateX(-50%) translateY(-120px);
      z-index: 1000001; padding: 14px 28px; border-radius: 999px;
      font: 700 18px Poppins, sans-serif; color: #fff; text-align: center;
      max-width: 90vw; pointer-events: none;
      animation: mbbanner 4s ease forwards;
    }
    .mb-banner.mb-sad {
      background: rgba(120, 15, 60, .92); border: 2px solid #ff7aa8;
      box-shadow: 0 0 30px rgba(255, 60, 120, .8);
    }
    .mb-banner.mb-cheer {
      background: linear-gradient(90deg, #8e2de2, #ec4899, #f59e0b);
      border: 2px solid #fff; box-shadow: 0 0 36px rgba(255, 200, 80, .9);
    }
    @keyframes mbbanner {
      0%   { transform: translateX(-50%) translateY(-120px); opacity: 0; }
      12%  { transform: translateX(-50%) translateY(0); opacity: 1; }
      85%  { transform: translateX(-50%) translateY(0); opacity: 1; }
      100% { transform: translateX(-50%) translateY(-120px); opacity: 0; }
    }
    .mb-flash {
      position: fixed; inset: 0; pointer-events: none; z-index: 1000000;
      box-shadow: inset 0 0 140px rgba(255, 0, 80, .65);
      animation: mbflash 1s ease-out forwards;
    }
    @keyframes mbflash { from { opacity: 1; } to { opacity: 0; } }
    .mb-fall {
      position: fixed; top: -50px; z-index: 1000000; pointer-events: none;
      animation-name: mbfall; animation-timing-function: linear;
      animation-fill-mode: forwards;
    }
    @keyframes mbfall { to { transform: translateY(115vh) rotate(360deg); } }
    .mb-burst {
      position: fixed; z-index: 1000000; pointer-events: none;
      animation: mbburst 1.4s ease-out forwards;
    }
    @keyframes mbburst {
      0%   { opacity: 1; transform: translate(-50%, -50%) scale(1); }
      100% { opacity: 0; transform: translate(calc(-50% + var(--bx)), calc(-50% + var(--by))) scale(.3) rotate(260deg); }
    }
  `;
  d.head.appendChild(style);

  var ctx = null;

  function audio() {
    if (!ctx) {
      var AC = P.AudioContext || P.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
    }
    if (ctx.state === 'suspended') ctx.resume();
    return ctx;
  }

  function tone(freq, start, dur, type, vol) {
    var c = audio();
    if (!c) return;
    var o = c.createOscillator();
    var g = c.createGain();
    var peak = Math.max((vol || 0.3) * P.__mbVol, 0.0002);
    o.type = type || 'sine';
    o.frequency.setValueAtTime(freq, c.currentTime + start);
    g.gain.setValueAtTime(0.0001, c.currentTime + start);
    g.gain.exponentialRampToValueAtTime(peak, c.currentTime + start + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, c.currentTime + start + dur);
    o.connect(g);
    g.connect(c.destination);
    o.start(c.currentTime + start);
    o.stop(c.currentTime + start + dur + 0.05);
  }

  function banner(text, cls) {
    var b = d.createElement('div');
    b.className = 'mb-banner ' + cls;
    b.textContent = text;
    d.body.appendChild(b);
    setTimeout(function () { b.remove(); }, 4200);
  }

  function flash() {
    var f = d.createElement('div');
    f.className = 'mb-flash';
    d.body.appendChild(f);
    setTimeout(function () { f.remove(); }, 1100);
  }

  function rain(symbols, count) {
    for (var i = 0; i < count; i++) {
      (function (n) {
        setTimeout(function () {
          var s = d.createElement('span');
          s.className = 'mb-fall';
          s.textContent = symbols[Math.floor(Math.random() * symbols.length)];
          s.style.left = (Math.random() * 100) + 'vw';
          s.style.fontSize = (18 + Math.random() * 22) + 'px';
          s.style.animationDuration = (2 + Math.random() * 2) + 's';
          d.body.appendChild(s);
          setTimeout(function () { s.remove(); }, 4500);
        }, n * 60);
      })(i);
    }
  }

  function burst() {
    var cx = P.innerWidth / 2;
    var cy = P.innerHeight / 2;
    var sy = ['✨', '⭐', '🌟', '💫', '🎉', '💖'];
    for (var i = 0; i < 60; i++) {
      var s = d.createElement('span');
      s.className = 'mb-burst';
      s.textContent = sy[Math.floor(Math.random() * sy.length)];
      s.style.left = cx + 'px';
      s.style.top = cy + 'px';
      s.style.fontSize = (16 + Math.random() * 26) + 'px';
      var ang = Math.random() * 6.2832;
      var dist = 120 + Math.random() * (Math.min(P.innerWidth, P.innerHeight) / 2);
      s.style.setProperty('--bx', (Math.cos(ang) * dist) + 'px');
      s.style.setProperty('--by', (Math.sin(ang) * dist) + 'px');
      d.body.appendChild(s);
      (function (el) { setTimeout(function () { el.remove(); }, 1500); })(s);
    }
  }

  P.mbFx = function (type, msg, sfx) {
    if (type === 'heart_lost') {
      banner(msg, 'mb-sad');
      flash();
      rain(['💔', '💧', '🥀'], 16);
      if (sfx) {
        tone(440, 0, 0.28, 'sine', 0.4);
        tone(370, 0.25, 0.28, 'sine', 0.4);
        tone(294, 0.5, 0.7, 'triangle', 0.45);
      }
    } else {
      banner(msg, 'mb-cheer');
      burst();
      rain(['✨', '⭐', '🎉', '💖', '🌟'], 40);
      if (sfx) {
        var notes = [523, 659, 784, 1047, 1319];
        for (var i = 0; i < notes.length; i++) {
          tone(notes[i], i * 0.12, 0.35, 'triangle', 0.35);
        }
        for (var j = 0; j < 8; j++) {
          tone(1500 + Math.random() * 1500, 0.6 + j * 0.07, 0.12, 'sine', 0.15);
        }
      }
    }
  };
})();
"""

components.html(
    "<script>var cfg = "
    + json.dumps({"volume": master_volume / 100})
    + ";" + FX_JS + "</script>",
    height=0
)


# ---------------- AUTO-PLAY DEFAULT MUSIC ----------------

AUTOPLAY_JS = """
(function () {
  if (window.__mbMusic) return;
  window.__mbMusic = true;

  var overlayShown = false;

  function showOverlay() {
    if (overlayShown) return;
    overlayShown = true;

    var o = document.createElement('div');
    o.id = 'mb-music-overlay';
    o.style.cssText =
      'position:fixed;inset:0;z-index:2000000;display:flex;' +
      'align-items:center;justify-content:center;flex-direction:column;' +
      'background:rgba(15,5,45,.82);backdrop-filter:blur(6px);cursor:pointer;';
    o.innerHTML =
      '<div style="font-size:64px">🎵</div>' +
      '<div style="margin-top:12px;padding:16px 36px;border-radius:999px;' +
      'font:700 20px Poppins,sans-serif;color:#fff;' +
      'background:linear-gradient(90deg,#8e2de2,#ec4899,#22d3ee);' +
      'box-shadow:0 0 30px rgba(236,72,153,.8);">' +
      'Tap to start the detective music</div>';

    o.addEventListener('click', function () {
      document.querySelectorAll('audio').forEach(function (a) {
        a.muted = false;
        a.dataset.mbDone = '1';
        a.play().catch(function () {});
      });
      o.remove();
    });

    document.body.appendChild(o);
  }

  function tick() {
    document.querySelectorAll('audio').forEach(function (a) {
      if (a.dataset.mbDone || a.dataset.mbTrying) return;

      if (!a.paused) { a.dataset.mbDone = '1'; return; }

      a.dataset.mbTrying = '1';
      var p = a.play();

      if (p && p.then) {
        p.then(function () {
          a.dataset.mbDone = '1';
        }).catch(function () {
          delete a.dataset.mbTrying;
          showOverlay();          // browser blocked it: ask for one tap
        });
      }
    });
  }

  setInterval(tick, 700);
})();
"""

components.html(
    "<script>"
    "var d = window.parent.document;"
    "if (!d.getElementById('mb-autoplay')) {"
    "  var s = d.createElement('script');"
    "  s.id = 'mb-autoplay';"
    "  s.textContent = " + json.dumps(AUTOPLAY_JS) + ";"
    "  d.body.appendChild(s);"
    "}"
    "</script>",
    height=0
)

# ---------------- HEARTS BAR (TOP OF PAGE, LIVE TIMER) ----------------

HEART_REGEN_SECONDS = 1800   # 30 minutes per heart



def hearts_bar():
    """Hearts + countdown. The timer ticks in the browser, so the
    app no longer reloads every second (this was the main lag)."""
    update_hearts()

    hearts = st.session_state.hearts
    last_lost = st.session_state.last_heart_lost
    full = hearts >= 5 or last_lost is None

    remaining = 0
    if not full:
        elapsed = (datetime.now() - last_lost).total_seconds()
        remaining = int(max(
            0, HEART_REGEN_SECONDS - (elapsed % HEART_REGEN_SECONDS)
        ))

    icons = "❤️" * hearts + "🖤" * (5 - hearts)

    bar_html = """
<style>
  body { margin: 0; background: transparent; }
  .bar {
    display: flex; justify-content: space-between; align-items: center;
    height: 56px; box-sizing: border-box; padding: 0 18px;
    background: rgba(25, 12, 60, .85);
    border: 1px solid rgba(255, 157, 230, .5); border-radius: 16px;
    font-family: Poppins, 'Segoe UI', sans-serif; color: #fff;
  }
  .icons { font-size: 24px; letter-spacing: 5px; }
  .timer { font-weight: 600; font-size: 15px; }
  @media (max-width: 480px) {
    .bar { padding: 0 10px; }
    .icons { font-size: 17px; letter-spacing: 2px; }
    .timer { font-size: 12px; }
  }
</style>
<div class="bar">
  <div class="icons">__ICONS__</div>
  <div class="timer" id="t"></div>
</div>
<script>
  var left = __LEFT__, full = __FULL__;
  var t = document.getElementById('t');
  function show() {
    if (full) { t.textContent = '✨ All hearts full!'; return; }
    if (left <= 0) { t.textContent = '❤️ New heart ready!'; return; }
    var m = Math.floor(left / 60), s = left % 60;
    t.textContent = '⏳ Next heart in ' +
      String(m).padStart(2, '0') + ':' + String(s).padStart(2, '0');
    left--;
    setTimeout(show, 1000);
  }
  show();
</script>
"""
    bar_html = (
        bar_html
        .replace("__ICONS__", icons)
        .replace("__LEFT__", str(remaining))
        .replace("__FULL__", "true" if full else "false")
    )

    components.html(bar_html, height=62)


hearts_bar()


# ---------------- ONE-TIME GENDER QUESTION (existing players) ----------------

if not st.session_state.get("gender_asked"):
    with st.container(border=True):
        st.markdown("👋 **Quick question:** which avatar should we show for you?")
        g1, g2, g3 = st.columns(3)
        for col, label, value in (
            (g1, "👦 Boy", "Male"),
            (g2, "👧 Girl", "Female"),
            (g3, "🔤 Use my first letter", "Not mentioned"),
        ):
            if col.button(label, key=f"pick_gender_{value}",
                          use_container_width=True):
                db.set_gender(st.session_state.current_user, value)
                st.session_state.gender = value
                st.session_state.gender_asked = 1
                st.rerun()

# ---------------- HOME PAGE ----------------


if page == "🏠 Home":


    st.title("🔍 Welcome to MysteryBox AI")
    st.subheader("Every mystery hides a secret. Every clue tells a story.")

    # ---------- WELCOME BACK: where the player left off ----------
    prev = st.session_state.get("welcome_back")
    if prev:
        seen = (prev.get("logout_time") or prev.get("last_activity")
                or prev.get("login_time") or "")[:16].replace("T", " ")
        st.success(f"👋 Welcome back, {st.session_state.current_user}! "
                   f"Last seen: {seen}")

        w1, w2, w3, w4 = st.columns(4)
        w1.metric("🏅 Level", st.session_state.level)
        w2.metric("⭐ XP", st.session_state.xp)
        w3.metric("🪙 Coins", st.session_state.coins)
        w4.metric("❤️ Hearts", st.session_state.hearts)

        if st.session_state.game_questions and not st.session_state.game_finished:
            st.info(
                f"🎮 Unfinished case: {st.session_state.game_category} · "
                f"{st.session_state.game_topic}, question "
                f"{st.session_state.game_index + 1} of "
                f"{len(st.session_state.game_questions)}. "
                "Open 🎮 Game Zone to continue."
            )

        my_levels = db.get_category_levels(st.session_state.current_user)
        if my_levels:
            top = sorted(my_levels.values(), key=lambda r: -r["level"])[:3]
            st.caption("🗺️ Your best categories: " + " · ".join(
                f"{r['category']} Lv {r['level']}" for r in top))


    st.markdown("""
    <div class="hero-glass">
        <h1>🗝️ THE MYSTERY AWAITS YOU</h1>
        <p>Investigate real-world inspired problems, solve fictional
        mysteries, challenge your brain and uncover hidden secrets.</p>
    </div>
    """, unsafe_allow_html=True)


    st.write("")


    col1, col2, col3 = st.columns(3)


    with col1:
        st.metric("Mystery Categories", len(categories))


    with col2:
        st.metric("Game Types", len(activity_types))


    with col3:
        st.metric("Available Hearts", st.session_state.hearts)


    st.markdown("### 🔎 Choose Your Adventure")


    col1, col2 = st.columns(2)


    with col1:
        st.info("🕵️ **Investigate Mysteries**\n\nExplore cases, suspects and hidden clues.")


    with col2:
        st.info("🧩 **Play Brain Games**\n\nSolve quizzes, riddles and puzzles.")


# ---------------- MYSTERY CASES ----------------


elif page == "📁 Mystery Cases":


    st.title("📁 Mystery Investigation Room")
    st.write("Choose your investigation preferences.")


    selected_category = st.selectbox(
        "Select Category",
        list(categories.keys())
    )


    selected_topic = st.selectbox(
        "Select Mystery Topic",
        categories[selected_category]
    )


    age_group = st.selectbox(
        "Select Age Group",
        ["Children (6-12)", "Teenagers (13-17)", "Adults (18+)", "All Ages"]
    )


    difficulty = st.select_slider(
        "Select Difficulty",
        options=["Easy", "Medium", "Hard"]
    )


    generation_mode = st.radio(
        "Generation Mode",
        ["Category Based", "Random Mystery"],
        horizontal=True
    )


    if st.button("🗝️ OPEN MYSTERY BOX", use_container_width=True):


        if generation_mode == "Random Mystery":
            selected_category = random.choice(list(categories.keys()))
            selected_topic = random.choice(categories[selected_category])


        with st.spinner("🔍 Detective is preparing your case..."):


            prompt = f"""
            You are the MysteryBox AI chief detective.


            Create an engaging interactive mystery.


            Category: {selected_category}
            Topic: {selected_topic}
            Age group: {age_group}
            Difficulty: {difficulty}


            Include:
            - A captivating title and introduction
            - A detailed mystery scenario
            - Three suspects
            - Five numbered clues
            - Three investigation questions
            - Three progressive hints
            - A separate final solution for the game master


            Do not reveal the final solution in the player-facing case.
            Keep the content age-appropriate.


            For real-world inspired cases, use fictional names and
            scenarios. Do not present invented events as real facts.
            """


            try:
                st.session_state.current_case = generate_content(prompt)
                st.session_state.chat_history = []
            except Exception:
                st.error("🕵️ The detective AI is busy right now. "
                         "Please wait a few seconds and try again.")


    if st.session_state.current_case:
        st.divider()
        st.markdown("## 🕵️ YOUR CASE FILE")
        st.markdown(st.session_state.current_case)


        st.download_button(
            "📥 Download Case File",
            st.session_state.current_case,
            file_name="MysteryBox_Case.txt"
        )



# ---------------- GAME ZONE ----------------

elif page == "🎮 Game Zone":

    st.title("🎮 MysteryBox Game Zone")
    st.write("Choose your category and solve five interactive questions!")


    # ---------------- GAME SETTINGS ----------------


    selected_category = st.selectbox(
        "Choose Category",
        list(categories.keys()),
        key="game_category_choice"
    )


    selected_topic = st.selectbox(
        "Choose Topic",
        categories[selected_category],
        key="game_topic_choice"
    )


    selected_activity = st.selectbox(
        "Choose Activity",
        ["Mixed Challenge"] + activity_types,
        key="game_activity_choice"
    )


    selected_age = st.selectbox(
        "Player Age Group",
        ["Children (6-12)", "Teenagers (13-17)",
         "Adults (18+)", "All Ages"],
        key="game_age_choice"
    )


    # ---------- CATEGORY LEVEL (1–100) decides the difficulty ----------
    cat_level = db.get_category_level(
        st.session_state.current_user, selected_category
    )
    game_difficulty = level_band(cat_level)

    st.markdown(
        f"#### 🗺️ Level {cat_level} / {LEVELS_PER_CATEGORY} · {game_difficulty}"
    )
    st.progress(
        cat_level / LEVELS_PER_CATEGORY,
        text=f"Get {PASS_MARK} of 5 correct to unlock Level {cat_level + 1}"
        if cat_level < LEVELS_PER_CATEGORY else "👑 Category mastered!"
    )
    st.caption("Levels 1–33 Easy · 34–66 Medium · 67–100 Hard")

    with st.expander("🗺️ My level map",
    expanded=not st.session_state.game_questions):
        level_map(cat_level)


    # ---------------- GENERATE CHALLENGE ----------------


    if st.button("🎲 GENERATE CHALLENGE", use_container_width=True):

        if selected_activity == "Mixed Challenge":
            type_rule = (
                "Create these five question types in this order: "
                "image, emoji_scene, find_difference, mcq, riddle."
            )
        else:
            forced = ACTIVITY_TO_TYPE[selected_activity]
            type_rule = (
                f'ALL five questions must use question_type = "{forced}". '
                "Do not use any other type."
            )

        prompt = f"""
You are the MysteryBox AI Game Master.


Generate EXACTLY FIVE interactive questions.


Category: {selected_category}
Topic: {selected_topic}
Activity: {selected_activity}
Age group: {selected_age}
Difficulty: {game_difficulty}
Category level: {cat_level} of 100 (make questions slightly harder as the level rises within this difficulty)





{type_rule}

Use ONLY these question_type values:
mcq, image, emoji_scene, riddle, puzzle, text, true_false,
word_scramble, find_difference, matching, spot_odd, detective


Every question must contain these fields:
- title
- question_type
- question
- options
- correct_answer
- accepted_answers
- hint
- explanation
- image_search
- visual_a
- visual_b


IMPORTANT RULES:


1. MCQ:
   - Provide exactly four options.
   - correct_answer must exactly match one option.
   - The player must select an option.


2. IMAGE (photo question):
   - image_search: 1-3 simple English words naming ONE concrete,
     photographable object, animal, place or person type
     (e.g. "sunglasses", "magnifying glass", "Bengal tiger",
     "Taj Mahal"). Never abstract ideas like "secret identity".
     Never empty. Never a sentence.
   - Ask ONE question answerable by LOOKING at the photo
     (e.g. "Which animal is shown?").
   - Provide exactly four options; correct_answer must match one exactly.
   - ALSO fill visual_a with a 3-4 line emoji illustration of the same
     subject (used if the photo cannot load).

2b. EMOJI_SCENE:
   - visual_a: an emoji scene of 2-4 lines (max 8 emojis per line),
     no words inside it.
   - Ask a question that needs studying the scene (count, position,
     missing item, pattern).
   - Provide exactly four options; correct_answer must match exactly.
   - Never reveal the answer in the question text.

3. FIND_DIFFERENCE:
   - visual_a and visual_b: two emoji grids, 3 rows x 5 emojis each,
     identical except for ONE changed emoji.
   - Ask "Which row contains the difference?" with four options:
     ["Row 1", "Row 2", "Row 3", "No difference"].
   - correct_answer must match one option exactly.


4. RIDDLE:
   - Give one clear riddle.
   - Provide a short answer.


5. PUZZLE:
   - Give enough information to solve the puzzle.
   - Do not make the answer ambiguous.


6. TRUE_FALSE:
   - options must be ["True", "False"].
   - correct_answer must be either "True" or "False".


7. WORD_SCRAMBLE:
   - Give a scrambled word in the question.
   - correct_answer must be the correctly arranged word.


8. MATCHING:
   - Give a simple matching challenge.
   - Explain the expected answer format in the question.


9. SPOT_ODD:
   - Give four options.
   - Ask the player to identify the odd one out.
   - correct_answer must exactly match one option.


10. DETECTIVE:
    - Give a short mystery with enough clues to solve it.
    - Ask one clear question.


11. For text answers, include reasonable alternative spellings
    or answer forms in accepted_answers.


12. Keep questions age-appropriate and relevant to the selected topic.


13. Do not reveal answers in the question text.


14. Return ONLY valid JSON. Do not include Markdown or explanations
    outside the JSON.


Use this exact structure:


{{
  "questions": [
    {{
      "title": "Question title",
      "question_type": "mcq",
      "question": "Question text",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": "Option B",
      "accepted_answers": [],
      "hint": "Helpful hint",
      "explanation": "Explanation of the answer",
      "image_search": "",
      "visual_a": "",
      "visual_b": ""
    }}
  ]
}}
"""


        with st.spinner("🔍 Preparing your detective challenge..."):


            try:
                content = generate_content(prompt)
                questions = parse_game_questions(content)



                # Retrieve real images for image questions
                for q in questions:

                    q["image_data"] = None

                    if q["question_type"] == "image":

                        search_query = q.get(
                            "image_search", ""
                        ).strip()

                        # Fallback if Gemini returns an empty search query
                        if not search_query:
                            search_query = q.get("question", "")

                        with st.spinner("🖼️ Finding your mystery image..."):

                            q["image_data"] = find_image(
                                search_query
                            )

                        if q["image_data"] is None:
                            st.warning(
                                f"No image found for: {search_query}"
                            )


                st.session_state.game_questions = questions
                st.session_state.game_index = 0
                st.session_state.game_answered = False
                st.session_state.game_feedback = ""
                st.session_state.game_hint_visible = False
                st.session_state.game_finished = False


                st.session_state.game_category = selected_category
                st.session_state.game_topic = selected_topic
                st.session_state.game_activity = selected_activity


                st.session_state.game_round += 1

                st.session_state.game_difficulty = game_difficulty
                st.session_state.game_cat_level = cat_level
                st.session_state.round_correct = 0
                st.session_state.round_wrong = 0
                st.session_state.level_result = None
                save_game_state()


                st.rerun()


            except Exception as e:
                st.error(f"Could not generate the challenge: {e}")


    if st.session_state.pop("resumed_game", False) and st.session_state.game_questions:
        st.info(
            f"▶️ Welcome back! Continuing your saved case: "
            f"{st.session_state.game_category} · {st.session_state.game_topic}"
        )


    # ---------------- COMPLETION SCREEN ----------------


    if st.session_state.game_finished:


        st.balloons()
        st.success("🏆 Investigation Completed!")


        result = st.session_state.get("level_result")
        if result:
            st.write(f"This round: **{result['score']} / 5** correct")
            if result["passed"] and result["new"] > result["old"]:
                teddy_walk(result["old"], result["new"], level_band(result["new"]))
            elif result["passed"]:
                st.success("👑 You've mastered all 100 levels in this category!")
            else:
                st.warning(f"You need {PASS_MARK} correct answers to pass "
                           f"Level {result['old']}. Try again!")


        if st.button("🔄 Play Another Challenge"):


            st.session_state.game_questions = []
            st.session_state.game_index = 0
            st.session_state.game_answered = False
            st.session_state.game_feedback = ""
            st.session_state.game_hint_visible = False
            st.session_state.game_finished = False
            st.session_state.level_result = None


            st.rerun()



    # ---------------- DISPLAY ONE QUESTION AT A TIME ----------------

    elif st.session_state.game_questions:

        questions = st.session_state.game_questions
        index = st.session_state.game_index

        # Safety check
        if index >= len(questions):
            st.session_state.game_finished = True
            st.rerun()

        else:

            # Get current question
            q = questions[index]

            # Define question type before using it
            question_type = q.get(
                "question_type", ""
            ).strip().lower()

            st.divider()

            st.progress(
                (index + 1) / len(questions),
                text=f"Question {index + 1} of {len(questions)}"
            )

            st.subheader(f"🕵️ {q.get('title', 'Detective Challenge')}")

            # ---------- 1. VISUAL FIRST ----------
            if question_type == "image":
                image_data = q.get("image_data")

                if image_data and image_data.get("bytes"):
                    st.image(
                        BytesIO(image_data["bytes"]),
                        caption=image_data.get("title", "Mystery Image"),
                        use_container_width=True
                    )
                    with st.expander("📸 Image Credits"):
                        st.write(f"**Artist:** {image_data.get('artist', 'Unknown')}")
                        st.write(f"**License:** {image_data.get('license', 'Unknown')}")
                        st.markdown(f"[Original]({image_data['source']})")
                else:
                    show_emoji_card(q.get("visual_a"),
                                    "🖼️ Photo unavailable – study this clue")
                    if st.button("🔄 Retry Image",
                                 key=f"retry_image_{st.session_state.game_round}_{index}"):
                        q["image_data"] = find_image(
                            q.get("image_search", "") or q.get("question", ""))
                        save_game_state()
                        st.rerun()

            elif question_type == "emoji_scene":
                show_emoji_card(q.get("visual_a"), "🔍 Study the scene")

            elif question_type == "find_difference":
                col1, col2 = st.columns(2)
                with col1:
                    show_emoji_card(q.get("visual_a"), "🔍 Picture A")
                with col2:
                    show_emoji_card(q.get("visual_b"), "🔍 Picture B")

            # ---------- 2. QUESTION BELOW THE PICTURE ----------
            st.markdown(f"#### ❓ {q.get('question', '')}")

            # ---------------- ANSWER INPUT ----------------

            answer = None

            if not st.session_state.game_answered:

                if question_type in [
                    "mcq", "true_false", "spot_odd",
                    "image", "emoji_scene", "find_difference"
                ]:

                    options = q.get("options", [])

                    if options:
                        answer = st.radio(
                            "Choose your answer:",
                            options,
                            index=None,
                            key=f"answer_{st.session_state.game_round}_{index}"
                        )
                    else:
                        st.error("This question has no answer options.")

                else:
                    answer = st.text_input(
                        "Enter your answer:",
                        key=f"answer_{st.session_state.game_round}_{index}",
                        placeholder="Type your answer here..."
                    )


                # ---------------- HINT (costs coins) ----------------

                if not st.session_state.game_hint_visible:
                    if st.button(
                        f"💡 Buy Hint ({HINT_COST} 🪙)",
                        key=f"hint_{st.session_state.game_round}_{index}"
                    ):
                        if st.session_state.coins >= HINT_COST:
                            st.session_state.coins -= HINT_COST
                            st.session_state.game_hint_visible = True
                            st.session_state.hints_used += 1
                            save_current_progress()
                            save_game_state()
                            st.rerun()
                        else:
                            st.warning("Not enough coins for a hint.")
                else:
                    st.info(f"💡 Hint: {q.get('hint', 'No hint available.')}")


                # ---------------- SUBMIT ANSWER ----------------

                if st.button(
                    "✅ Submit Answer",
                    use_container_width=True,
                    key=f"submit_{st.session_state.game_round}_{index}"
                ):

                    if answer is None or not str(answer).strip():
                        st.warning("Please enter or select an answer.")

                    elif st.session_state.hearts <= 0:
                        st.warning(
                            "You have no hearts remaining. "
                            "Please wait for regeneration."
                        )

                    else:
                        accepted = [str(a) for a in q.get("accepted_answers", [])]
                        accepted.append(str(q.get("correct_answer", "")))

                        typed_question = question_type not in [
                            "mcq", "true_false", "spot_odd",
                            "image", "emoji_scene", "find_difference"
                        ]
                        is_correct = answer_matches(
                            answer, accepted, allow_typos=typed_question
                        )

                        st.session_state.game_answered = True

                        old_level = st.session_state.level

                        if is_correct:
                            st.session_state.game_feedback = "correct"
                            st.session_state.correct += 1
                            st.session_state.xp += 20
                            st.session_state.coins += 10
                            st.session_state.round_correct += 1
                            st.session_state.level = (
                                st.session_state.xp // 100 + 1
                            )

                            if st.session_state.level > old_level:
                                queue_event("level_up")
                        else:
                            st.session_state.game_feedback = "incorrect"
                            st.session_state.wrong += 1
                            st.session_state.round_wrong += 1
                            lose_heart()
                            queue_event("heart_lost")

                        save_current_progress()

                        db.add_game_history(
                            st.session_state.current_user,
                            category=st.session_state.game_category,
                            topic=st.session_state.game_topic,
                            activity=st.session_state.game_activity,
                            difficulty=st.session_state.game_difficulty,
                            cat_level=st.session_state.game_cat_level,
                            question=q.get("question", ""),
                            player_answer=str(answer),
                            correct_answer=str(q.get("correct_answer", "")),
                            is_correct=is_correct,
                            xp_earned=20 if is_correct else 0,
                            hint_used=st.session_state.game_hint_visible
                        )

                        save_game_state()
                        st.rerun()


            # ---------------- REVEAL RESULT ----------------

            else:

                if st.session_state.game_feedback == "correct":
                    st.success(
                        "🎉 Correct answer! Excellent detective work! "
                        "+20 XP and +10 coins."
                    )
                else:
                    st.error("❌ Not quite right. One heart has been lost.")

                st.markdown(
                    f"**Correct Answer:** {q.get('correct_answer', '')}"
                )

                st.info(
                    f"📖 **Explanation:** "
                    f"{q.get('explanation', 'No explanation available.')}"
                )

                # ---------------- NEXT QUESTION ----------------

                if index < len(questions) - 1:

                    if st.button(
                        "➡️ Next Question",
                        use_container_width=True,
                        key=f"next_{st.session_state.game_round}_{index}"
                    ):
                        st.session_state.game_index += 1
                        st.session_state.game_answered = False
                        st.session_state.game_feedback = ""
                        st.session_state.game_hint_visible = False
                        save_game_state()
                        st.rerun()

                else:

                    if st.button(
                        "🏆 Complete Investigation",
                        use_container_width=True,
                        key=f"complete_{st.session_state.game_round}"
                    ):
                        st.session_state.game_finished = True
                        passed = st.session_state.round_correct >= PASS_MARK
                        old_cat = st.session_state.game_cat_level
                        new_cat = db.finish_category_round(
                            st.session_state.current_user,
                            st.session_state.game_category,
                            st.session_state.round_correct,
                            st.session_state.round_wrong,
                            passed
                        )
                        st.session_state.level_result = {
                            "passed": passed, "old": old_cat, "new": new_cat,
                            "score": st.session_state.round_correct
                        }
                        db.clear_game_progress(st.session_state.current_user)
                        queue_event("quest_complete")
                        st.rerun()

    else:

        st.info(
            "🎮 Choose your category, topic and activity, "
            "then click GENERATE CHALLENGE to begin!"
        )


# ---------------- DETECTIVE CHAT ----------------


elif page == "💬 Detective Chat":


    st.title("💬 Ask the AI Detective")


    if not st.session_state.current_case:
        st.warning(
            "Generate a mystery case first in the Mystery Cases section."
        )

    else:
        st.markdown("### 🔍 Your Current Investigation")

        # Display previous messages
        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        # Chat input
        question = st.chat_input(
            "Ask the detective about your clues..."
        )

        if question:

            # Save user question
            st.session_state.chat_history.append({
                "role": "user",
                "content": question
            })


            with st.chat_message("user"):
                st.markdown(question)


            with st.chat_message("assistant"):


                with st.spinner("🔍 Examining the evidence..."):

                    try:
                        chat_prompt = f"""
You are the MysteryBox AI detective assistant.

CURRENT MYSTERY CASE:
{st.session_state.current_case}

PREVIOUS CONVERSATION:
{st.session_state.chat_history[:-1]}

PLAYER QUESTION:
{question}

INSTRUCTIONS:
1. Answer based on the current mystery case.
2. Explain clues clearly.
3. Guide the player without immediately revealing the solution.
4. Do not invent evidence or suspects.
5. Reveal the final solution only if explicitly requested.
6. Keep answers engaging and easy to understand.
"""

                        answer = generate_content(chat_prompt)

                        if not answer or not answer.strip():
                            answer = "I couldn't generate a response. Please try again."

                        st.markdown(answer)

                        # Save assistant response
                        st.session_state.chat_history.append({
                            "role": "assistant",
                            "content": answer
                        })

                    except Exception as e:
                        st.error(f"Detective Chat Error: {e}")



# ---------------- DASHBOARD ----------------


elif page == "🏆 My Dashboard":


    st.title("🏆 Detective Dashboard")
    st.subheader("Your investigation progress")


    col1, col2, col3 = st.columns(3)


    col1.metric("⭐ Total XP", st.session_state.xp)
    col2.metric("🪙 Coins", st.session_state.coins)
    col3.metric("🏅 Level", st.session_state.level)


    col1, col2, col3 = st.columns(3)


    col1.metric("❤️ Hearts", st.session_state.hearts)
    col2.metric("✅ Correct", st.session_state.correct)
    col3.metric("❌ Incorrect", st.session_state.wrong)


    st.progress(
        (st.session_state.xp % 100) / 100,
        text="Progress towards next level"
    )


    st.markdown("### 🔍 Detective Statistics")


    total = st.session_state.correct + st.session_state.wrong


    accuracy = (
        st.session_state.correct / total * 100
        if total else 0
    )


    st.write(f"Answer accuracy: {accuracy:.1f}%")
    st.write(f"Hints used: {st.session_state.hints_used}")

    # ---------- RANK ----------
    st.markdown(f"### 🎖️ Rank: {rank_title(st.session_state.level)}")
    st.caption("Rookie → Investigator (Lv 5) → Detective (Lv 15) → Master Detective (Lv 30)")

    # ---------- COIN SHOP ----------
    st.markdown("### 🪙 Coin Shop")
    if st.button(f"❤️ Refill 1 heart ({HEART_COST} 🪙)",
                 disabled=st.session_state.hearts >= 5):
        if st.session_state.coins >= HEART_COST:
            st.session_state.coins -= HEART_COST
            st.session_state.hearts += 1
            if st.session_state.hearts >= 5:
                st.session_state.last_heart_lost = None
            save_current_progress()
            st.rerun()
        else:
            st.warning("Not enough coins.")

    # ---------- CATEGORY LEVELS ----------
    st.markdown("### 🗺️ Category Levels")
    my_levels = db.get_category_levels(st.session_state.current_user)
    level_rows = []
    for cat in categories:
        lv = my_levels.get(cat, {}).get("level", 1)
        level_rows.append({
            "Category": cat,
            "Level": f"{lv} / {LEVELS_PER_CATEGORY}",
            "Difficulty": level_band(lv)
        })
    st.dataframe(pd.DataFrame(level_rows), hide_index=True,
                 use_container_width=True)


# ---------------- MY HISTORY ----------------

elif page == "📜 My History":

    st.title("📜 My Case History")
    my_rows = db.get_game_history(username=st.session_state.current_user)

    if not my_rows:
        st.info("No games played yet. Visit 🎮 Game Zone to start!")
    else:
        hist = pd.DataFrame(my_rows)
        hist["result"] = hist["is_correct"].map({1: "✅ Correct", 0: "❌ Wrong"})
        hist["played_at"] = hist["played_at"].str[:16].str.replace("T", " ")

        st.subheader("🎯 Accuracy by category (%)")
        st.bar_chart(
            hist.groupby("category")["is_correct"].mean().mul(100).round(1)
        )

        st.dataframe(
            hist[["played_at", "category", "topic", "activity", "cat_level",
                  "question", "player_answer", "correct_answer",
                  "result", "xp_earned"]],
            hide_index=True, use_container_width=True
        )


# ---------------- LEADERBOARD ----------------

elif page == "🏅 Leaderboard":

    st.title("🏅 Detective Leaderboard")
    st.caption("Top detectives ranked by XP. Updates automatically every 30 seconds.")

    @st.fragment(run_every="30s")
    def show_leaderboard():
        board = db.get_leaderboard()

        rows = [
            {
                "Rank": i,
                "Detective": p["username"],
                "Title": rank_title(p["level"]),
                "Level": p["level"],
                "XP": p["xp"],
                "Correct": p["correct"],
                "Wrong": p["wrong"]
            }
            for i, p in enumerate(board, start=1)
        ]

        if rows:
            st.table(pd.DataFrame(rows).set_index("Rank"))
        else:
            st.info("No players on the leaderboard yet.")

    show_leaderboard()

    # ---------- ADMIN ONLY: normal users never see this ----------
    if is_admin:
        st.divider()
        st.subheader("🛡️ Admin only: delete a row")

        names = [
            p["username"] for p in db.get_leaderboard(1000)
            if p["username"].lower() != ADMIN_USERNAME
        ]

        if names:
            target = st.selectbox("Select player", names, key="lb_delete_choice")

            sure = st.checkbox(
                f"I understand {target} will be deleted permanently",
                key="lb_delete_sure"
            )

            if st.button("🗑️ Delete this row"):
                if not is_admin:
                    st.error("Access denied.")
                elif sure:
                    db.delete_player(target)
                    st.toast(f"{target} was deleted.")
                    st.rerun()
                else:
                    st.warning("Tick the confirmation box first.")
        else:
            st.info("No other players to delete.")



# ---------------- RATINGS & REVIEWS ----------------

elif page == "⭐ Ratings & Reviews":

    st.title("⭐ Ratings & Reviews")
    st.caption("Tell other detectives what you think of MysteryBox AI.")

    username = st.session_state.current_user

    if st.session_state.pop("review_message", None):
        st.success("💖 Thank you! Your review has been saved.")

    # ---------- SUMMARY ----------
    summary = db.get_review_summary()
    total_reviews = summary["count"]

    col1, col2 = st.columns([1, 2])

    with col1:
        st.metric(
            "Average rating",
            f"{summary['average']:.1f} / 5" if total_reviews else "No ratings yet"
        )
        st.markdown(
            f"<div style='font-size:26px'>"
            f"{star_text(round(summary['average']))}</div>",
            unsafe_allow_html=True
        )
        st.caption(f"Based on {total_reviews} review(s)")

    with col2:
        for stars in range(5, 0, -1):
            n = summary["breakdown"].get(stars, 0)
            share = n / total_reviews if total_reviews else 0
            st.progress(share, text=f"{stars} ⭐  —  {n} review(s)")

    st.divider()

    # ---------- WRITE / EDIT YOUR REVIEW ----------
    my_review = db.get_user_review(username)

    st.subheader("✍️ Edit your review" if my_review else "✍️ Write a review")

    with st.form("review_form"):

        rating = st.select_slider(
            "Your rating",
            options=[1, 2, 3, 4, 5],
            value=my_review["rating"] if my_review else 5,
            format_func=lambda n: "⭐" * n
        )

        description = st.text_area(
            "Your review",
            value=(my_review["description"] or "") if my_review else "",
            max_chars=500,
            placeholder="What did you enjoy? What can be better?"
        )

        submitted = st.form_submit_button(
            "📨 SAVE REVIEW", use_container_width=True
        )

    if submitted:
        if len(description.strip()) < 3:
            st.warning("Please write a few words about your experience.")
        else:
            db.save_review(username, rating, description)
            st.session_state.review_message = True
            st.rerun()

    if my_review:
        if st.button("🗑️ Delete my review", key="delete_my_review"):
            db.delete_user_review(username)
            st.rerun()

    st.divider()

    # ---------- ALL REVIEWS ----------
    st.subheader("💬 What detectives are saying")

    reviews = db.get_reviews(limit=50)

    if not reviews:
        st.info("No reviews yet. Be the first detective to leave one!")

    for r in reviews:
        name = escape(r["username"])
        text = escape(r["description"] or "").replace("\n", "<br>")
        date = (r["created_at"] or "")[:10]
        you = " (you)" if r["username"] == username else ""

        st.markdown(
            "<div class='review-card'>"
            "<div class='review-head'>"
            f"<b>🕵️ {name}{you}</b><span>{star_text(r['rating'])}</span>"
            "</div>"
            f"<div class='review-text'>{text}</div>"
            f"<div class='review-date'>{date}</div>"
            "</div>",
            unsafe_allow_html=True
        )

        if is_admin and r["username"] != username:
            if st.button("🗑️ Delete review", key=f"admin_del_review_{r['id']}"):
                db.delete_review(r["id"])
                st.rerun()


# ---------------- ADMIN PANEL ----------------

elif page == "🛡️ Admin Panel":

    if not is_admin:
        st.error("Access denied.")
        st.stop()

    st.title("🛡️ Admin Panel")

    def csv_button(df, name, key):
        st.download_button(
            f"📥 Download {name} (CSV / opens in Excel)",
            df.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"{name}_{datetime.now():%Y%m%d}.csv",
            mime="text/csv", key=key
        )

    (players_tab, logins_tab, games_tab, detail_tab,
     reviews_tab, board_tab, backup_tab) = st.tabs([
        "👥 Players", "🕒 Logins", "🎮 Game History", "🔎 Player Detail",
        "⭐ Reviews", "🏅 Leaderboard Control", "💾 Backup"
    ])

    # ---------- PLAYERS ----------
    with players_tab:
        pdf = pd.DataFrame(db.get_all_players())
        st.metric("Total players", len(pdf))
        q_name = st.text_input("🔍 Search name or Gmail", key="adm_p_search")
        if q_name and not pdf.empty:
            pdf = pdf[
                pdf["username"].str.contains(q_name, case=False, na=False, regex=False)
                | pdf["email"].fillna("").str.contains(q_name, case=False, regex=False)
            ]
        st.dataframe(pdf, use_container_width=True, hide_index=True)
        csv_button(pdf, "players", "dl_players")

    # ---------- LOGINS ----------
    with logins_tab:
        ldf = pd.DataFrame(db.get_login_history())
        if ldf.empty:
            st.info("No logins yet.")
        else:
            st.metric("Total logins", len(ldf))
            l_name = st.text_input("🔍 Search player", key="adm_l_search")
            if l_name:
                ldf = ldf[ldf["username"].str.contains(
                    l_name, case=False, na=False, regex=False)]
            st.markdown("**Logins per player**")
            st.dataframe(
                ldf.groupby("username").size().rename("total_logins")
                .reset_index().sort_values("total_logins", ascending=False),
                hide_index=True, use_container_width=True
            )
            st.markdown("**All sessions** (minutes = session length)")
            st.dataframe(ldf, hide_index=True, use_container_width=True)
            csv_button(ldf, "login_history", "dl_logins")

    # ---------- GAME HISTORY ----------
    with games_tab:
        f1, f2, f3, f4 = st.columns(4)
        g_name = f1.text_input("Player name", key="adm_g_name")
        g_dates = f2.date_input("Date range", value=[], key="adm_g_dates")
        g_cat = f3.selectbox("Category", ["All"] + list(categories), key="adm_g_cat")
        g_res = f4.selectbox("Result", ["All", "Correct", "Wrong"], key="adm_g_res")

        g_start, g_end = (
            (g_dates[0], g_dates[1])
            if isinstance(g_dates, (list, tuple)) and len(g_dates) == 2
            else (None, None)
        )

        gdf = pd.DataFrame(db.get_game_history(
            search=g_name or None, start=g_start, end=g_end,
            category=None if g_cat == "All" else g_cat,
            correct=None if g_res == "All" else (g_res == "Correct")
        ))
        st.metric("Answers found", len(gdf))
        st.dataframe(gdf, hide_index=True, use_container_width=True)
        if not gdf.empty:
            csv_button(gdf, "game_history", "dl_games")

    # ---------- PLAYER DETAIL ----------
    with detail_tab:
        all_usernames = [p["username"] for p in db.get_all_players()]
        who = st.selectbox("Choose a player", all_usernames, key="adm_detail")

        if who:
            p = db.get_player_details(who)
            c1, c2 = st.columns([1, 3])
            with c1:
                try:
                    Image.open(BytesIO(p["profile_pic"])).verify()
                    st.image(p["profile_pic"], width=110)
                except Exception:
                    st.markdown(avatar_html(who, p.get("gender")),
                                unsafe_allow_html=True)
            with c2:
                total = p["correct"] + p["wrong"]
                st.markdown(
                    f"**{who}** · {p.get('email') or '-'} · {p.get('gender')}  \n"
                    f"Joined: {(p.get('created_at') or '')[:10]} · "
                    f"{rank_title(p['level'])}"
                )
                m1, m2, m3, m4, m5 = st.columns(5)
                m1.metric("Level", p["level"])
                m2.metric("XP", p["xp"])
                m3.metric("Coins", p["coins"])
                m4.metric("Hearts", p["hearts"])
                m5.metric("Accuracy",
                          f"{p['correct'] / total * 100:.0f}%" if total else "-")

            st.markdown("#### 🗺️ Category levels")
            st.dataframe(pd.DataFrame(list(db.get_category_levels(who).values())),
                         hide_index=True, use_container_width=True)
            st.markdown("#### 🕒 Logins")
            st.dataframe(pd.DataFrame(db.get_login_history(who)),
                         hide_index=True, use_container_width=True)
            st.markdown("#### 🎮 Game history")
            st.dataframe(pd.DataFrame(db.get_game_history(username=who)),
                         hide_index=True, use_container_width=True)

    # ---------- REVIEWS DASHBOARD ----------
    with reviews_tab:
        rdf = pd.DataFrame(db.get_reviews(limit=100000))
        if rdf.empty:
            st.info("No reviews yet.")
        else:
            rdf["group"] = rdf["rating"].apply(
                lambda r: "😊 Positive" if r >= 4
                else ("😐 Neutral" if r == 3 else "😞 Negative")
            )
            counts = rdf["group"].value_counts()
            k = st.columns(4)
            for col, g in zip(k, ["😊 Positive", "😐 Neutral", "😞 Negative"]):
                n = int(counts.get(g, 0))
                col.metric(g, n, f"{n / len(rdf) * 100:.0f}%", delta_color="off")
            k[3].metric("Average", f"{rdf['rating'].mean():.1f} ★")

            pick = st.selectbox(
                "Show", ["All", "😊 Positive", "😐 Neutral", "😞 Negative"],
                key="adm_rev_group"
            )
            view = rdf if pick == "All" else rdf[rdf["group"] == pick]

            for r in view.itertuples():
                with st.container(border=True):
                    st.markdown(
                        f"**{escape(r.username)}** · {star_text(r.rating)} · "
                        f"{r.group} · {str(r.created_at)[:10]}"
                    )
                    st.write(r.description or "")
                    if st.button("🗑️ Delete", key=f"adm_rev_{r.id}"):
                        db.delete_review(r.id)
                        st.rerun()

            csv_button(view, "reviews", "dl_reviews")

    # ---------- LEADERBOARD CONTROL (fixed heading order) ----------
    with board_tab:
        st.subheader("🚫 Remove a player from the leaderboard")
        visible = [p["username"] for p in db.get_leaderboard(1000)]
        if visible:
            chosen = st.selectbox("Select player", visible, key="hide_choice")

            if st.button("🚫 Remove from leaderboard"):
                db.set_leaderboard_hidden(chosen, True)
                st.toast(f"{chosen} removed from the leaderboard.")
                st.rerun()
        else:
            st.info("No visible players on the leaderboard.")

        st.divider()
        st.subheader("♻️ Hidden players")
        hidden = db.get_hidden_players()

        if hidden:
            restore = st.selectbox("Select player to restore",
                                   [p["username"] for p in hidden],
                                   key="restore_choice")
            if st.button("♻️ Show on leaderboard again"):
                db.set_leaderboard_hidden(restore, False)
                st.toast(f"{restore} is back on the leaderboard.")
                st.rerun()

            st.dataframe(hidden, use_container_width=True, hide_index=True)
        else:
            st.caption("No hidden players.")

        st.divider()
        st.subheader("⚠️ Delete a player permanently")
        all_names = [p["username"] for p in db.get_all_players()
                     if p["username"].lower() != ADMIN_USERNAME]
        if all_names:
            to_delete = st.selectbox("Select player to delete", all_names,
                                     key="delete_choice")
            confirm_text = st.text_input(f"Type  {to_delete}  to confirm deletion",
                                         key="delete_confirm")
            if st.button("🗑️ DELETE PLAYER PERMANENTLY"):
                if confirm_text.strip() == to_delete:
                    db.delete_player(to_delete)
                    st.toast(f"{to_delete} was deleted.")
                    st.rerun()
                else:
                    st.error("The typed name does not match. Nothing was deleted.")
        else:
            st.info("No other players to delete.")

    # ---------- BACKUP ----------
    with backup_tab:
        st.caption("A copy is also saved automatically every day in the "
                   "'backups' folder next to mysterybox.db (last 10 days kept).")
        if st.button("📦 Prepare full backup"):
            st.session_state.backup_bytes = db.database_bytes()
        if st.session_state.get("backup_bytes"):
            st.download_button(
                "💾 Download mysterybox backup (.db)",
                st.session_state.backup_bytes,
                file_name=f"mysterybox_backup_{datetime.now():%Y%m%d_%H%M}.db",
                mime="application/octet-stream"
            )


# Save "last seen" at most once a minute instead of on every click.
# (Progress is already saved whenever it changes.)
now_ts = time.time()
if now_ts - st.session_state.get("last_activity_saved", 0) > 60:
    db.update_last_activity(st.session_state.current_user)
    st.session_state.last_activity_saved = now_ts




st.divider()

st.caption("🕵️ MysteryBox AI | Every clue brings you closer to the truth.")


show_pending_events()
