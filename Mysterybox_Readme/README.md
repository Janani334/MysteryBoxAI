# 🕵️ MysteryBox AI – The Digital Detective Agency
 
#### *Every mystery hides a secret. Every clue tells a story.*
 
MysteryBox AI is an **AI-powered detective and brain-game web application** built with **Python**, **Streamlit** and **Google Gemini**. Players open AI-generated mystery cases, solve interactive challenges, earn XP and coins, climb 100 levels in every category and compete with other players on a live leaderboard.
 
#### Live Website: [jm-mysteryboxai.streamlit.app](https://jm-mysteryboxai.streamlit.app)
 
---
 
## 🎬 Demo Video
 
![MysteryBox AI Demo Video](../Demo_Vdo/MysteryBox_Vdo.mp4)
 
---
 
## 📑 Table of Contents
 
1. [About the Project](#-about-the-project)
2. [Why This Project?](#-why-this-project)
3. [Objectives](#-objectives)
4. [How the App Works](#%EF%B8%8F-how-the-app-works)
5. [Features](#-features)
6. [Game Rules and Reward System](#%EF%B8%8F-game-rules-and-reward-system)
7. [Categories and Activities](#%EF%B8%8F-categories-and-activities)
8. [Tech Stack](#%EF%B8%8F-tech-stack)
9. [System Architecture](#%EF%B8%8F-system-architecture)
10. [Database Design](#%EF%B8%8F-database-design)
11. [Project Structure](#-project-structure)
12. [Installation and Setup](#-installation-and-setup)
13. [Deployment](#%EF%B8%8F-deployment)
14. [Security](#-security)
15. [What I Did in This Project](#-what-i-did-in-this-project)
16. [Challenges Faced and Solutions](#-challenges-faced-and-solutions)
17. [What I Learned](#-what-i-learned)
18. [Future Improvements](#-future-improvements)
19. [Conclusion](#-conclusion)
20. [Author](#-author)
---
 
## 📖 About the Project
 
MysteryBox AI turns learning and problem-solving into a detective adventure. Instead of reading questions from a fixed list, every mystery case and every game question is **created fresh by Google Gemini AI** based on the category, topic, activity type, age group and difficulty the player chooses.
 
The app works like a complete game platform:
 
- Players **create an account** and log in
- They **investigate mysteries** and **play brain games**
- They **earn XP, coins and ranks** as they improve
- Their **progress is saved permanently** so they can continue any time
- An **admin panel** lets the owner monitor and manage the whole app
---
 
## 💡 Why This Project?
 
#### The Problem
Most quiz and puzzle apps use a **fixed question bank**. After a few rounds, players start seeing the same questions again and lose interest. Many learning apps also feel like a boring test rather than a fun experience.
 
#### My Solution
I built MysteryBox AI to solve these problems:
 
- **Unlimited fresh content** – Generative AI creates new mysteries and questions every time
- **Learning through play** – Knowledge is wrapped inside detective stories and games
- **Motivation through rewards** – Levels, hearts, coins, ranks and a leaderboard keep players coming back
- **Suitable for everyone** – Content adjusts for children, teenagers and adults
- **Real-world learning** – Topics like cyber safety, online scams, first aid and finance teach useful life skills
#### Personal Motivation
I also wanted to challenge myself to build a **complete, real-world application** from start to finish, including AI integration, user accounts, a cloud database, security, an admin panel and cloud deployment.
 
---
 
## 🎯 Objectives
 
- Build an interactive web app that uses **Generative AI** to create unique content
- Design a **game system** with levels, rewards and penalties
- Store user data **securely and permanently** in a cloud database
- Save and restore game progress across visits
- Provide an **admin dashboard** to monitor players and activity
- Deploy the app online so anyone can use it
---
 
## ⚙️ How the App Works
 
#### Step 1 – Create an Account
The player signs up with a Gmail address, username, password and gender (used for a default avatar), and accepts the Terms and Conditions.
 
#### Step 2 – Log In
The player logs in using either their Gmail or username. A secure cookie keeps them logged in for future visits.
 
#### Step 3 – Choose a Challenge
The player selects a **category**, **topic**, **activity type** and **age group**.
 
#### Step 4 – AI Generates the Content
The app sends a carefully designed prompt to **Google Gemini**, which returns the mystery case or five questions in a structured format.
 
#### Step 5 – Play and Solve
Questions appear one at a time with pictures, emoji scenes, options or text boxes. The player can buy hints using coins.
 
#### Step 6 – Earn Rewards
Correct answers give XP and coins. Wrong answers cost a heart. Scoring 3 out of 5 unlocks the next level.
 
#### Step 7 – Track Progress
The dashboard, history page and leaderboard show how the player is improving over time.
 
---
 
## ✨ Features
 
### 1. User Authentication
 
#### Sign Up
- Gmail address validation
- Unique username check
- Password with a minimum of 8 characters
- Password confirmation
- Gender selection for the default avatar
- Terms and Conditions acceptance
#### Login
- Login with **Gmail or username**
- **"Remember me"** using secure browser cookies
- Separate, protected **Admin Login**
#### Profile
- Upload a **profile picture**
- Automatic **boy / girl / letter avatar** when no picture is uploaded
- Change gender or remove the photo
- Logout button that clears the session safely
### 2. Home Page
 
#### Welcome Back Section
- Greets returning players by name with their **last seen** time
- Shows current **Level, XP, Coins and Hearts**
- Reminds the player about any **unfinished game** and which question they stopped at
- Displays the player's **top 3 categories**
#### Overview
- Number of mystery categories and game types
- Available hearts
- Quick links to investigate mysteries or play brain games
### 3. Mystery Cases (Investigation Room)
 
#### Case Options
- Select **category** and **topic**
- Select **age group**: Children (6–12), Teenagers (13–17), Adults (18+) or All Ages
- Select **difficulty**: Easy, Medium or Hard
- Choose **Category Based** or **Random Mystery** mode
#### Every AI-Generated Case Includes
- A captivating title and introduction
- A detailed mystery scenario
- **Three suspects**
- **Five numbered clues**
- **Three investigation questions**
- **Three progressive hints**
- A hidden final solution
#### Extra
- **Download the case file** as a text file
- Age-appropriate content with fictional names for real-world inspired cases
### 4. Game Zone
 
#### Interactive Gameplay
- **Five questions per round**, shown one at a time
- Multiple choice options or typed answers depending on the activity
- **Buy hints** with coins
- Explanation shown after every answer
#### Smart Visuals
- Real photos fetched automatically from **Wikimedia Commons**
- **Openverse** used as a backup image source
- **Retry Image** button if a picture does not load
- Large styled **emoji scene cards** for emoji quizzes
#### Smart Answer Checking
- Accepts small **spelling mistakes** in typed answers using text-similarity matching
#### Progress Saving
- Unfinished games are saved automatically
- The player returns to the **same question with the same picture** on the next visit
#### Level System
- **100 levels in each category**
- Difficulty rises automatically with the level
- Progress bar and **animated level map** showing the player moving to the next level
### 5. Detective Chat
 
- Ask the **AI Detective** questions about the current case
- The AI **guides the player** with clues instead of giving away the answer
- The final solution is revealed **only when the player asks for it**
- Full chat history is shown during the session
### 6. Detective Dashboard
 
#### Statistics
- XP, coins, level and hearts
- Correct answers, wrong answers and hints used
#### Rank System
- **Rookie → Investigator (Level 5) → Detective (Level 15) → Master Detective (Level 30)**
#### Coin Shop
- Refill a heart using coins
#### Category Levels
- Table showing the player's level in every category
### 7. My Case History
 
- **Accuracy by category** bar chart
- Full table of every question played: date, category, topic, activity, level, question, player's answer, correct answer, result and XP earned
### 8. Leaderboard
 
- Top detectives **ranked by XP**
- **Auto-refreshes every 30 seconds**
- Shows only public game stats – private details are never shown
### 9. Ratings and Reviews
 
- Overall **average star rating** and total number of reviews
- Players can **write, edit or delete** their own review
- See what other detectives are saying
### 10. Music and Sound
 
#### Background Music
- Turn music **on or off**
- Play the **default music track**
- Paste a **direct audio URL**, a **YouTube link** or a **Spotify link**
#### Sound Effects
- Sound effects on or off
- **Volume slider**
#### Visual Effects
- Pop-up notifications for **level-ups** and **lost hearts**
- Sparkle effects
- **Magic pointer** cursor effect (can be turned off)
- Custom **dark purple and pink theme**
### 11. Admin Panel
 
The admin panel is visible **only to the app owner**.
 
#### Players
- Total number of players and player list
#### Logins
- Login activity and session length
#### Game History
- Answers given by players, with filters
#### Player Detail
- Profile summary, category levels, logins and games of a single player
#### Reviews
- View and moderate reviews
#### Leaderboard Control
- Hide or show players on the leaderboard and remove accounts
#### Backup
- Download a full data backup
- Export tables as **CSV files** (open in Excel)
---
 
## 🕹️ Game Rules and Reward System
 
#### Rewards and Penalties
 
| Action | Result |
|---|---|
| Correct answer | +20 XP and +10 coins |
| Wrong answer | Lose 1 heart |
| Buy a hint | Costs 10 coins |
| Refill a heart | Costs 30 coins |
| New player | Starts with 5 hearts and 50 coins |
 
#### Hearts
 
| Rule | Details |
|---|---|
| Maximum hearts | 5 |
| Regeneration | 1 heart every 30 minutes |
| No hearts left | Player must wait or buy a heart with coins |
 
#### Levels
 
| Levels | Difficulty |
|---|---|
| 1 – 33 | Easy |
| 34 – 66 | Medium |
| 67 – 100 | Hard |
 
#### Passing a Level
- Answer **at least 3 out of 5** questions correctly to unlock the next level
- Complete all 100 levels to **master** the category
#### Ranks
 
| Player Level | Rank |
|---|---|
| 1 – 4 | Rookie |
| 5 – 14 | Investigator |
| 15 – 29 | Detective |
| 30+ | Master Detective |
 
---
 
## 🗂️ Categories and Activities
 
#### 18 Categories
 
| Category | Topics |
|---|---|
| Detective & Crime | Missing Object, Secret Identity, Fictional Crime, Unsolved Mystery |
| Cyber & Technology | Online Scam, Fake Website, Cyber Safety, AI Mystery |
| Education & Knowledge | Science, Mathematics, History, General Knowledge |
| Social & Society | Social Media, Community Problems, Environment |
| Fun & Games | Riddles, Logic Puzzles, Treasure Hunt, Escape Room |
| Entertainment | Movie Mystery, Music Mystery, Character Quiz |
| Science & Nature | Space, Animals, Ocean, Nature |
| History | Ancient Civilizations, Lost Treasures, Historical Secrets |
| Career & Business | Resume Challenge, Interview Challenge, Business Mystery |
| Money & Finance | Financial Scam, Budget Challenge, Shopping Investigation |
| Relationships | Friendship, Trust, Communication |
| Food & Lifestyle | Food Mystery, Restaurant Mystery, Daily Life |
| Travel & Adventure | Missing Luggage, Travel Puzzle, Map Investigation |
| Health & Safety | Safety Awareness, First Aid Quiz, Health Myths |
| Psychology | Memory Challenge, Human Behaviour, Observation |
| Everyday Life | Household Mystery, Neighbourhood Puzzle |
| Art & Creativity | Painting Mystery, Creative Puzzle |
| Fantasy & Supernatural | Haunted House, Ghost Mystery, Magical World |
 
#### 12 Activity Types
 
| # | Activity | # | Activity |
|---|---|---|---|
| 1 | MCQ Quiz | 7 | Detective Investigation |
| 2 | Picture Challenge | 8 | True or False |
| 3 | Emoji Scene Quiz | 9 | Word Scramble |
| 4 | Riddle | 10 | Find the Difference |
| 5 | Brain Puzzle | 11 | Matching Puzzle |
| 6 | Logic Challenge | 12 | Spot the Odd One Out |
 
---
 
## 🛠️ Tech Stack
 
| Area | Technology | Purpose |
|---|---|---|
| Language | Python | Core programming language |
| Web Framework | Streamlit | User interface and app pages |
| Styling | HTML, CSS, JavaScript | Custom design, animations, level map and sounds |
| AI Model | Google Gemini | Generates mysteries, questions and chat replies |
| AI Framework | LangChain | Connects the app to Gemini |
| Database | Supabase (PostgreSQL) | Cloud database for users, progress, history and reviews |
| Database Driver | psycopg2 | Connects Python to PostgreSQL |
| Image APIs | Wikimedia Commons, Openverse | Free real photos for picture challenges |
| Image Processing | Pillow | Profile picture handling |
| Data Handling | Pandas | Tables, charts and CSV exports |
| Sessions | streamlit-cookies-controller | "Remember me" login |
| Configuration | python-dotenv | Loads settings from the `.env` file |
| Version Control | Git and GitHub | Code storage and version history |
| Deployment | Streamlit Community Cloud | Hosts the live website |
 
---
 
## 🏗️ System Architecture
 
MysteryBox AI follows a **three-tier architecture**.
 
```
               ┌───────────────────────┐
               │    Player / Admin     │
               │  (Browser or Mobile)  │
               └───────────┬───────────┘
                           │
          ┌────────────────▼────────────────┐
          │    Streamlit Community Cloud    │
          │  ┌───────────┐   ┌────────────┐ │
          │  │  app.py   │──►│database.py │ │
          │  │ UI + Logic│   │ Data Layer │ │
          │  └──┬─────┬──┘   └─────┬──────┘ │
          └─────┼─────┼────────────┼────────┘
                │     │            │
   ┌────────────▼┐ ┌──▼─────────┐ ┌▼───────────────┐
   │ Google      │ │ Image APIs │ │ Supabase       │
   │ Gemini AI   │ │ Wikimedia  │ │ PostgreSQL     │
   │ (LangChain) │ │ Openverse  │ │ Cloud Database │
   └─────────────┘ └────────────┘ └────────────────┘
```
 
#### Layers
1. **Presentation layer** – Streamlit web interface with custom CSS and JavaScript
2. **Application layer (`app.py`)** – Authentication, sessions, game logic and AI prompt handling
3. **Data layer (`database.py`)** – Reads and writes all data in a cloud PostgreSQL database
#### Flow
1. The player chooses options in the Streamlit app
2. The app builds a prompt and sends it to **Gemini** through LangChain
3. Gemini returns the content in **JSON format**
4. The app checks and cleans the questions
5. Images are fetched from **Wikimedia Commons or Openverse** when needed
6. Answers, rewards and progress are saved permanently in the **cloud database**
---
 
## 🗄️ Database Design
 
The app uses **Supabase (PostgreSQL)**, a cloud database, so data stays safe even when the app restarts or is updated.
 
| Table | What It Stores |
|---|---|
| `players` | Account details, hashed password, avatar settings and game stats |
| `login_activity` | Login and logout times and session length |
| `sessions` | Hashed login tokens for "remember me" |
| `game_progress` | Unfinished game saved question by question |
| `game_history` | Every question answered and whether it was correct |
| `category_progress` | The player's level (1–100) in each category |
| `reviews` | Star ratings and written reviews |
 
#### Database Features
- **Permanent cloud storage** – data is not lost on app restarts or new deployments
- **Row Level Security** enabled on all tables
- Tables are **created automatically** on the first run
- One-click **data backup** and CSV export from the admin panel
---
 
## 📂 Project Structure
 
```
MysteryBox-AI/
│
├── app.py              # Main Streamlit app: all pages, game logic and UI
├── database.py         # All database functions (Supabase PostgreSQL)
├── requirements.txt    # Python libraries needed
├── Audio_file.mp3      # Default background music
├── README.md           # Project documentation
└── .gitignore          # Keeps secrets and local files out of GitHub
```
 
---
 
## 💻 Installation and Setup
 
#### Prerequisites
- Python 3.10 or above
- A free **Google Gemini API key**
- A free **Supabase** project (PostgreSQL database)
#### Steps
1. Clone this repository
2. Install the libraries using `pip install -r requirements.txt`
3. Add your own API keys and database details in a `.env` file
4. Run the app using `streamlit run app.py`
5. Open `http://localhost:8501` in your browser
> 📝 All database tables are created automatically on the first run.
 
---
 
## ☁️ Deployment
 
The app is deployed on **Streamlit Community Cloud**.
 
#### Steps
1. Push the project to GitHub
2. Create a new app on **Streamlit Community Cloud** and select `app.py`
3. Add the API keys and database details in **Settings → Secrets**
4. Click **Deploy** 🚀
Every new push to GitHub updates the live website automatically, and all player data stays safe in the cloud database.
 
---
 
## 🔒 Security
 
#### Password Protection
- Passwords are **never stored as plain text**
- Passwords are hashed with a strong algorithm and a **unique random salt**
#### Session Protection
- Login tokens are created with a secure random generator
- Only a **hashed version** of each token is saved
- Tokens expire automatically
#### Admin Protection
- The admin area needs **multiple checks** before access is given
- Normal users cannot see the admin panel or admin controls
#### Data Protection
- API keys and database credentials are kept in `.env` or Streamlit Secrets, **never in the code**
- Secrets and local files are excluded from GitHub using `.gitignore`
- Database tables are protected with **Row Level Security**
- Private player details are visible **only to the admin**
---
 
## 👨‍💻 What I Did in This Project
 
#### AI Integration
- Connected **Google Gemini** to the app using **LangChain**
- Wrote detailed **prompts** for mystery cases, 12 activity types and the detective chat
- Made Gemini return **JSON**, then parsed and validated every question
- Added friendly error messages when the AI is busy
#### Game Design
- Designed the **level, heart, coin, XP and rank** systems
- Built **100 levels per category** with automatic difficulty
- Created an **animated level map** with HTML, CSS and JavaScript
- Added **typo-tolerant** answer checking
#### Database
- Designed **7 tables** for players, logins, sessions, progress, history, category levels and reviews
- Wrote all database functions in a separate `database.py` file
- Moved from a local database to **Supabase PostgreSQL** for permanent cloud storage
- Added **save and resume** for unfinished games
#### Authentication and Security
- Built sign up, login, logout and **"remember me"** cookies
- Added **password hashing** and **token hashing**
- Built a separate, protected **admin login**
#### Images and Media
- Fetched real images from **Wikimedia Commons** with **Openverse** as a backup
- Added background music with **YouTube and Spotify** support
- Added sound effects, sparkles, notifications and a magic pointer
#### Dashboards
- Built the player **dashboard**, **history page** with charts and a live **leaderboard**
- Built a **7-tab admin panel** with CSV exports and backups
#### Deployment
- Deployed the app on **Streamlit Community Cloud**
- Managed credentials safely using **Streamlit Secrets**
---
 
## 🧗 Challenges Faced and Solutions
 
| Challenge | Solution |
|---|---|
| AI sometimes returned badly formatted answers | Asked for strict JSON and added code to check and clean every question |
| Pictures did not always match or load | Used Wikimedia Commons first, Openverse as backup, shorter search words and a Retry button |
| Player data was lost whenever the cloud app restarted | Moved the database to **Supabase PostgreSQL** so data is stored permanently |
| Players lost progress after refreshing the page | Saved every game step in the database and restored it on login |
| Players had to log in every visit | Added secure cookie-based sessions |
| Typing small spelling mistakes marked answers wrong | Added similarity matching for typed answers |
| The music file reloaded on every click | Cached the file so it loads only once |
| Keeping secrets safe on GitHub | Used `.env`, Streamlit Secrets and `.gitignore` |
 
---
 
## 📚 What I Learned
 
- Building a **multi-page web app** with Streamlit and managing **session state**
- **Prompt engineering** to get structured, reliable output from an AI model
- Using **LangChain** with Google Gemini
- **Database design** and writing SQL queries
- Working with a **cloud PostgreSQL database** (Supabase)
- **Secure password storage** and cookie-based login
- Working with **public APIs** for images
- Designing **game mechanics** that keep users motivated
- Creating custom effects with **HTML, CSS and JavaScript** inside Streamlit
- **Deploying** an app and managing secrets in the cloud
- Debugging and improving an app step by step based on testing
---
 
## ✅ Conclusion
 
MysteryBox AI shows how **Generative AI and game design** can work together to make learning exciting. Every mystery and challenge is new, so players never run out of content. The level system, hearts, coins, ranks and leaderboard keep players motivated, while secure accounts and permanently saved progress give them a smooth experience every time they return.
 
Building this project helped me bring together **AI, web development, cloud databases, security, UI design and cloud deployment** in one complete, live application. It was a great learning journey, and I plan to keep improving it with new features.
 
---
 
## 👤 Author
 
#### Your Name
- LinkedIn: https://www.linkedin.com/in/m--janani
- GitHub: https://github.com/Janani334
- Email: jananim373@gmail.com
- Portfolio: https://jananimuruganportfolio.netlify.app
---
 
#### If you liked this project, please give it a star on GitHub!
 
#### *MysteryBox AI – Every clue brings you closer to the truth.*
 