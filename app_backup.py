
import os
import random
import streamlit as st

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

if not api_key:
    st.error("Gemini API key not found. Please check your .env file.")
    st.stop()

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    google_api_key=api_key,
    temperature=0.7
)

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

activity_types = [
    "MCQ Quiz",
    "Picture Challenge",
    "Riddle",
    "Brain Puzzle",
    "Logic Challenge",
    "Detective Investigation",
    "True or False",
    "Word Scramble"
]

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

    # Interactive Game Settings
    "game_questions": [],
    "game_index": 0,
    "game_answered": False,
    "game_feedback": "",
    "game_hint_visible": False,
    "game_finished": False
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ---------------- HEART REGENERATION ----------------

def update_hearts():
    last_lost = st.session_state.last_heart_lost

    if last_lost is None:
        return

    now = datetime.now()
    elapsed = now - last_lost
    recovered = int(elapsed.total_seconds() // 1800)

    if recovered > 0:
        old_hearts = st.session_state.hearts
        st.session_state.hearts = min(5, old_hearts + recovered)

        if st.session_state.hearts >= 5:
            st.session_state.last_heart_lost = None
        else:
            st.session_state.last_heart_lost += timedelta(
                minutes=30 * recovered
            )

def lose_heart():
    update_hearts()

    if st.session_state.hearts > 0:
        st.session_state.hearts -= 1

        if st.session_state.last_heart_lost is None:
            st.session_state.last_heart_lost = datetime.now()

def reward_player(correct):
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

# ---------------- CUSTOM DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #100d0a, #24180f, #100d0a);
    color: #f4e4c1;
}
h1, h2, h3 {
    color: #e6bd75 !important;
    font-family: Georgia, serif;
}
p, label, li {
    color: #f4e4c1;
}
section[data-testid="stSidebar"] {
    background: #1b130e;
    border-right: 1px solid #a87939;
}
div.stButton > button {
    background: linear-gradient(90deg, #70421e, #bd873e);
    color: white;
    border: 1px solid #e5bb75;
    border-radius: 12px;
    transition: 0.3s;
}
div.stButton > button:hover {
    box-shadow: 0 0 18px #d59b48;
    transform: scale(1.02);
}
div[data-testid="stMetric"] {
    background: #291c13;
    padding: 15px;
    border: 1px solid #946b39;
    border-radius: 12px;
}
hr {
    border-color: #805b32;
}


/* MysteryBox improved typography */

.stApp {
    font-size: 18px !important;
}

p, label, li, .stMarkdown {
    font-size: 18px !important;
    line-height: 1.7 !important;
}

h1 {
    font-size: 38px !important;
}

h2 {
    font-size: 30px !important;
}

h3 {
    font-size: 25px !important;
}

.stButton button {
    font-size: 18px !important;
    min-height: 48px;
}

section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label {
    font-size: 16px !important;
}



/* Larger and clearer typography */
html, body, [class*="st-"] {
    font-size: 17px !important;
}

.stApp {
    font-family: "Trebuchet MS", Arial, sans-serif;
}

h1 {
    font-size: 38px !important;
}

h2 {
    font-size: 30px !important;
}

h3 {
    font-size: 25px !important;
}

p, li, label, .stMarkdown {
    font-size: 18px !important;
    line-height: 1.7 !important;
}

.stButton button {
    font-size: 17px !important;
    min-height: 45px;
    font-weight: 600;
}

.stRadio label {
    font-size: 18px !important;
}

div[data-testid="stSidebar"] {
    font-size: 17px !important;
}


</style>
""", unsafe_allow_html=True)

# ---------------- SIDEBAR ----------------

update_hearts()

with st.sidebar:

    st.divider()

    st.markdown("### 🎵 Detective Sound Studio")

    music_enabled = st.toggle(
        "🎶 Background Music",
        value=False,
        key="music_enabled"
    )

    music_file = st.file_uploader(
        "Upload Background Music",
        type=["mp3", "wav"],
        key="music_file"
    )

    if music_enabled and music_file:
        st.audio(music_file, format="audio/mp3")

    sound_enabled = st.toggle(
        "🔔 Sound Effects",
        value=False,
        key="sound_enabled"
    )

    sound_file = st.file_uploader(
        "Upload Sound Effects",
        type=["mp3", "wav"],
        key="sound_file"
    )

    if sound_enabled and sound_file:
        st.audio(sound_file)

    st.markdown("# 🕵️ MysteryBox AI")
    st.caption("THE DIGITAL DETECTIVE AGENCY")

    st.divider()

    page = st.radio(
        "INVESTIGATION MENU",
        [
            "🏠 Home",
            "📁 Mystery Cases",
            "🎮 Game Zone",
            "💬 Detective Chat",
            "🏆 My Dashboard"
        ]
    )

    st.divider()

    st.markdown("### ❤️ Detective Energy")
    st.write("❤️ " * st.session_state.hearts +
             "🖤 " * (5 - st.session_state.hearts))

    st.caption("One heart regenerates every 30 minutes.")

    st.write(f"⭐ XP: {st.session_state.xp}")
    st.write(f"🪙 Coins: {st.session_state.coins}")
    st.write(f"🏅 Level: {st.session_state.level}")

# ---------------- HOME PAGE ----------------

if page == "🏠 Home":

    st.title("🔍 Welcome to MysteryBox AI")
    st.subheader("Every mystery hides a secret. Every clue tells a story.")

    st.markdown("""
    <div style="
        background:linear-gradient(120deg,#302014,#65401f,#24150e);
        padding:35px;
        border:2px solid #b88a4b;
        border-radius:20px;
        text-align:center;
        box-shadow:0 0 25px #78512b;
    ">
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

            st.session_state.current_case = generate_content(prompt)
            st.session_state.chat_history = []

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

    st.title("🎮 MysteryBox Interactive Game Zone")
    st.subheader("One question at a time. Every answer matters!")

    selected_activity = st.selectbox(
        "Choose Activity",
        activity_types
    )

    selected_age = st.selectbox(
        "Player Age Group",
        ["Children (6-12)", "Teenagers (13-17)", "Adults (18+)", "All Ages"]
    )

    game_difficulty = st.selectbox(
        "Difficulty Level",
        ["Easy", "Medium", "Hard"]
    )

    # Generate challenge
    if st.button("🎁 GENERATE CHALLENGE", use_container_width=True):

        with st.spinner("Preparing your challenge..."):

            prompt = f"""
            Generate exactly 5 questions for MysteryBox AI.

            Activity: {selected_activity}
            Age: {selected_age}
            Difficulty: {game_difficulty}

            Return ONLY valid JSON in this format:

            {{
                "questions": [
                    {{
                        "type": "mcq",
                        "question": "Question",
                        "options": ["A", "B", "C", "D"],
                        "answer": "Correct option",
                        "hint": "Helpful clue",
                        "explanation": "Answer explanation"
                    }}
                ]
            }}

            For riddles and puzzles, use type text.
            For picture challenges, use type picture and include visual.
            Never put answers outside the JSON.
            """

            try:
                result = generate_content(prompt)

                import json
                import re

                cleaned = re.sub(
                    r"```(?:json)?|```",
                    "",
                    result
                ).strip()

                data = json.loads(cleaned)
                questions = data["questions"]

                if len(questions) != 5:
                    raise ValueError("Five questions are required.")

                st.session_state.game_questions = questions
                st.session_state.game_index = 0
                st.session_state.game_answered = False
                st.session_state.game_feedback = ""
                st.session_state.game_hint_visible = False
                st.session_state.game_finished = False

            except Exception as e:
                st.error(f"Could not create questions: {e}")

    # Display current question
    questions = st.session_state.game_questions

    if questions and not st.session_state.game_finished:

        index = st.session_state.game_index
        q = questions[index]

        st.divider()

        st.progress(
            (index + 1) / len(questions),
            text=f"Question {index + 1} of {len(questions)}"
        )

        st.markdown(f"## 🕵️ {q['question']}")

        # Picture question
        if q["type"] == "picture":

            st.markdown(
                f"""
                <div style="font-size:65px;text-align:center;
                padding:30px;background:#302014;border-radius:15px;">
                {q.get('visual', '🔍 🗝️ 🕵️')}
                </div>
                """,
                unsafe_allow_html=True
            )

        # MCQ and picture answers
        if q["type"] in ["mcq", "picture"]:

            answer = st.radio(
                "Select your answer:",
                q["options"],
                index=None,
                key=f"answer_{index}",
                disabled=st.session_state.game_answered
            )

        # Riddle and puzzle answers
        else:

            answer = st.text_input(
                "Enter your answer:",
                key=f"text_answer_{index}",
                disabled=st.session_state.game_answered
            )

        # Hint button
        if not st.session_state.game_answered:

            if st.button("💡 Show Hint"):

                if st.session_state.coins >= 5:
                    st.session_state.coins -= 5
                    st.session_state.hints_used += 1
                    st.session_state.game_hint_visible = True
                    st.rerun()
                else:
                    st.warning("You need 5 coins for a hint.")

            if st.session_state.game_hint_visible:
                st.info(f"💡 {q['hint']}")

        # Submit answer
        if not st.session_state.game_answered:

            if st.button("🔎 SUBMIT ANSWER", use_container_width=True):

                if not answer or not str(answer).strip():
                    st.warning("Please enter or select an answer.")

                elif st.session_state.hearts <= 0:
                    st.warning("No hearts remaining. Please wait for refill.")

                else:
                    correct = (
                        str(answer).strip().lower()
                        == str(q["answer"]).strip().lower()
                    )

                    reward_player(correct)

                    st.session_state.game_answered = True
                    st.session_state.game_feedback = (
                        "correct" if correct else "wrong"
                    )

                    st.rerun()

        # Reveal answer only after submission
        if st.session_state.game_answered:

            if st.session_state.game_feedback == "correct":
                st.success("🎉 Correct! Excellent detective work!")
            else:
                st.error("❌ Incorrect! One heart lost.")

            st.info(f"Correct answer: {q['answer']}")
            st.write(f"📖 Explanation: {q['explanation']}")

            # Next question
            if index < len(questions) - 1:

                if st.button("➡️ NEXT QUESTION", use_container_width=True):

                    st.session_state.game_index += 1
                    st.session_state.game_answered = False
                    st.session_state.game_feedback = ""
                    st.session_state.game_hint_visible = False

                    st.rerun()

            else:

                if st.button("🏆 FINISH CHALLENGE", use_container_width=True):

                    st.session_state.game_finished = True
                    st.rerun()

    # Completion
    if st.session_state.game_finished:

        st.balloons()

        st.title("🏆 Challenge Completed!")

        st.metric("Correct Answers", st.session_state.correct)
        st.metric("Incorrect Answers", st.session_state.wrong)

        if st.button("🔄 PLAY AGAIN"):

            st.session_state.game_questions = []
            st.session_state.game_index = 0
            st.session_state.game_answered = False
            st.session_state.game_finished = False
            st.session_state.game_hint_visible = False

            st.rerun()


# ---------------- DETECTIVE CHAT ----------------

elif page == "💬 Detective Chat":

    st.title("💬 Ask the AI Detective")

    if not st.session_state.current_case:
        st.info("Generate a mystery case first to begin investigating.")
    else:
        st.markdown("### Your Current Investigation")

        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        question = st.chat_input("Ask the detective about your clues...")

        if question:
            st.session_state.chat_history.append({
                "role": "user",
                "content": question
            })

            with st.chat_message("user"):
                st.markdown(question)

            with st.chat_message("assistant"):
                with st.spinner("Examining the evidence..."):

                    chat_prompt = f"""
                    You are the MysteryBox AI detective assistant.

                    Current case:
                    {st.session_state.current_case}

                    Previous conversation:
                    {st.session_state.chat_history[:-1]}

                    Player question:
                    {question}

                    Explain clues and guide the investigation.
                    Do not reveal the final solution unless explicitly asked.
                    Do not invent evidence.
                    """

                    answer = generate_content(chat_prompt)
                    st.markdown(answer)

            st.session_state.chat_history.append({
                "role": "assistant",
                "content": answer
            })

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

st.divider()

st.caption("🕵️ MysteryBox AI | Every clue brings you closer to the truth.")
