# ⚔️ Solo Leveling: Self-Improvement

A gamified self-improvement and productivity tracker built with **Streamlit**.  
Inspired by RPG mechanics (XP, levels, quests, skills, stats, and ranks), this app helps you **level up your real life** while having fun.

---

## 🚀 Features
- **User Authentication** (Register/Login with secure bcrypt password hashing)
- **Skills Tracking**  
  - Add skills with descriptions  
  - Gain XP to level up skills  
  - XP also contributes to your global stats  

- **Quests System**  
  - Create daily, weekly, or urgent quests  
  - Rewards XP on completion (and penalties on failure)  
  - Track pending, completed, and overdue quests  

- **Stats & Attributes**  
  - Classic RPG-style stats: STR, INT, AGI, VIT, PER, MP  
  - Earn **stat points** on level-up and assign them  

- **Dashboard**  
  - Track pending quests, due dates, and your rank  
  - See XP progress and activity logs  

- **Ranks**  
  - Level-based ranking system (E → D → C → B → A → S)

- **Dark RPG-Themed UI**  
  - Neon-glow Solo Leveling inspired theme  
  - Custom CSS for immersive feel  

---

## 📦 Tech Stack
- [Streamlit](https://streamlit.io/) – UI Framework
- [SQLAlchemy](https://www.sqlalchemy.org/) – ORM + SQLite Database
- [Passlib (bcrypt)](https://passlib.readthedocs.io/en/stable/) – Secure password hashing
- [Pandas](https://pandas.pydata.org/) – Data display & manipulation
- Python Standard Libraries (`datetime`, `math`, `os`)

---

## 🛠️ Installation

Clone the repository:
```bash
git clone https://github.com/your-username/solo-leveling-app.git
cd solo-leveling-app
python -m venv venv
source venv/bin/activate   # On Mac/Linux
venv\Scripts\activate      # On Windows

