import streamlit as st
from datetime import datetime, date
from typing import Optional, List, Dict
from passlib.hash import bcrypt
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, Boolean, ForeignKey, DateTime, Text
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from passlib.hash import bcrypt
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, Boolean, ForeignKey, DateTime, Text


import pandas as pd
import math
import os

# ------------------------------
# THEME + GLOBAL CONFIG
# ------------------------------
st.set_page_config(
    page_title="Solo Leveling • Self-Improvement",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="expanded",
)

DARK_CSS = """
<style>
/* Dark neon Solo-Leveling feel */
:root { --bg:#0b1020; --panel:#121a2a; --accent:#6ea8ff; --glow:#7b7bff; --gold:#ffcc66; }
html, body, [data-testid="stAppViewContainer"] { background: radial-gradient(1200px 600px at 20% -10%, #121a2a55, transparent 60%), var(--bg) !important; }
[data-testid="stHeader"] { background: transparent; }
.sidebar .sidebar-content { background: var(--panel); }
.block-container { padding-top: 1rem; }

.neon { color: var(--accent); text-shadow: 0 0 10px var(--glow), 0 0 20px var(--glow); letter-spacing:.5px; }
.card {
  background: linear-gradient(180deg, #0f1626, #0c1322);
  border: 1px solid #1f2b45;
  border-radius: 18px;
  padding: 16px 18px;
  box-shadow: 0 0 0px rgba(0,0,0,.2), inset 0 0 40px rgba(68,71,255,.07);
}
.badge { display:inline-block; padding:.18rem .5rem; border-radius:999px; border:1px solid #2b3c66; color:#bcd2ff; font-size:.75rem; }
.stat { font-size:1.8rem; font-weight:700; color:#e7ecff; }
.xpbar { height: 10px; border-radius:999px; background:#1b2742; overflow:hidden; border:1px solid #2b3c66; }
.xpbar > div { height:100%; background: linear-gradient(90deg, #6ea8ff, #b59cff); box-shadow:0 0 12px #7b7bff; }
.button-like { border:1px solid #2b3c66; background:#141d31; padding:.5rem .8rem; border-radius:10px; }
.warning { color:#ff7b7b; }
.success { color:#7bffb2; }
.rank { font-weight:800; color:var(--gold); text-shadow:0 0 12px #ffefaa44; }
</style>
"""
st.markdown(DARK_CSS, unsafe_allow_html=True)

# ------------------------------
# DATABASE SETUP
# ------------------------------
Base = declarative_base()
DB_URL = "sqlite:///solo_leveling.db"
engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)

# MODELS
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, index=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    skills = relationship("Skill", back_populates="user", cascade="all, delete")
    quests = relationship("Quest", back_populates="user", cascade="all, delete")
    stats = relationship("Stat", uselist=False, back_populates="user", cascade="all, delete")

class Skill(Base):
    __tablename__ = "skills"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    name = Column(String)
    description = Column(Text, default="")
    xp = Column(Integer, default=0)
    level = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    user = relationship("User", back_populates="skills")

class Quest(Base):
    __tablename__ = "quests"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    title = Column(String)
    kind = Column(String)  # daily, weekly, urgent
    xp_reward = Column(Integer, default=20)
    penalty = Column(Integer, default=0)  # xp loss or fatigue increase
    due = Column(Date)
    completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    user = relationship("User", back_populates="quests")

class Stat(Base):
    __tablename__ = "stats"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    level = Column(Integer, default=1)
    xp = Column(Integer, default=0)
    str_ = Column(Integer, default=10)
    int_ = Column(Integer, default=10)
    agi = Column(Integer, default=10)
    vit = Column(Integer, default=10)
    per = Column(Integer, default=10)
    mp = Column(Integer, default=10)
    available_points = Column(Integer, default=0)
    user = relationship("User", back_populates="stats")

Base.metadata.create_all(engine)

# ------------------------------
# HELPERS: XP / LEVEL / RANK
# ------------------------------
def xp_to_next_level(level: int) -> int:
    # RPG-style curve: 100, 150, 210, ...
    return int(100 * (1.5 ** (level - 1)))

def add_xp(stat: Stat, amount: int):
    stat.xp += amount
    leveled = False
    while stat.xp >= xp_to_next_level(stat.level):
        stat.xp -= xp_to_next_level(stat.level)
        stat.level += 1
        stat.available_points += 3
        leveled = True
    return leveled

def add_skill_xp(skill: Skill, amount: int):
    skill.xp += amount
    # simple curve: 0-99 L1, 100-249 L2, etc.
    skill.level = max(1, 1 + int(math.log2(max(1, skill.xp) / 100 + 1)))
    return skill.level

def rank_from_level(level: int) -> str:
    # E, D, C, B, A, S
    if level < 5: return "E"
    if level < 10: return "D"
    if level < 15: return "C"
    if level < 20: return "B"
    if level < 30: return "A"
    return "S"

def ensure_user_stats(db, user: User):
    if not user.stats:
        user.stats = Stat(user_id=user.id)
        db.add(user.stats)
        db.commit()
        db.refresh(user)

# ------------------------------
# AUTH
# ------------------------------
def create_user(db, email, username, password) -> Optional[User]:
    if db.query(User).filter((User.email==email)|(User.username==username)).first():
        return None
    user = User(email=email, username=username, password_hash=bcrypt.hash(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    ensure_user_stats(db, user)
    return user

def authenticate(db, email_or_username, password) -> Optional[User]:
    user = db.query(User).filter(
        (User.email==email_or_username) | (User.username==email_or_username)
    ).first()
    if user and bcrypt.verify(password, user.password_hash):
        ensure_user_stats(db, user)
        return user
    return None

# ------------------------------
# SIDEBAR NAV
# ------------------------------
def sidebar(user: User):
    st.sidebar.markdown("### ⚔️ **Solo Leveling**")
    st.sidebar.caption("Level up your real-life skills.")
    choice = st.sidebar.radio(
        "Navigate",
        ["Dashboard", "Skills", "Quests", "Status", "Settings / Logout"],
        label_visibility="collapsed",
    )
    st.sidebar.markdown("---")
    st.sidebar.markdown(f"**Logged in as:** `{user.username}`")
    return choice

# ------------------------------
# PAGES
# ------------------------------
def page_dashboard(db, user: User):
    st.markdown("## <span class='neon'>NOTIFICATION</span>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1.5,1,1])
    with col1:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("### 🧭 Quests Overview")
        pending = db.query(Quest).filter(Quest.user_id==user.id, Quest.completed==False).count()
        due_today = db.query(Quest).filter(Quest.user_id==user.id, Quest.completed==False, Quest.due==date.today()).count()
        st.write(f"**Pending:** {pending}  •  **Due Today:** {due_today}")
        st.markdown("</div>", unsafe_allow_html=True)

    with col2:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("### 🧪 Rank")
        st.markdown(f"<div class='stat rank'>{rank_from_level(user.stats.level)}-RANK</div>", unsafe_allow_html=True)
        st.caption(f"Level {user.stats.level}")
        st.markdown("</div>", unsafe_allow_html=True)

    with col3:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("### ✨ XP")
        need = xp_to_next_level(user.stats.level)
        pct = int(100 * user.stats.xp / max(1, need))
        st.markdown(f"<div class='xpbar'><div style='width:{pct}%'></div></div>", unsafe_allow_html=True)
        st.caption(f"{user.stats.xp} / {need} XP")
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("### <span class='neon'>Activity</span>", unsafe_allow_html=True)
    skills = db.query(Skill).filter(Skill.user_id==user.id).all()
    if not skills:
        st.info("No skills yet. Add your first one in **Skills**.")
    else:
        data = [{"Skill": s.name, "Level": s.level, "XP": s.xp, "Created": s.created_at.strftime("%Y-%m-%d")} for s in skills]
        st.dataframe(pd.DataFrame(data), use_container_width=True)

def page_skills(db, user: User):
    st.markdown("## <span class='neon'>Skills</span>", unsafe_allow_html=True)
    with st.expander("➕ Add Skill", expanded=True):
        name = st.text_input("Skill name", placeholder="e.g., Coding, Fitness, Reading")
        desc = st.text_area("Description", height=80, placeholder="What does leveling up mean for this skill?")
        if st.button("Add Skill", use_container_width=True):
            if name.strip():
                s = Skill(user_id=user.id, name=name.strip(), description=desc.strip())
                db.add(s); db.commit()
                st.success(f"Added **{name}**")
                st.rerun()
            else:
                st.error("Enter a skill name.")

    skills = db.query(Skill).filter(Skill.user_id==user.id).all()
    cols = st.columns(3)
    for i, s in enumerate(skills):
        with cols[i % 3]:
            st.markdown("<div class='card'>", unsafe_allow_html=True)
            st.markdown(f"#### {s.name} <span class='badge'>Lv. {s.level}</span>", unsafe_allow_html=True)
            st.caption(s.description or "No description")
            # Quick add XP
            xp_gain = st.number_input(f"XP to add to {s.name}", min_value=1, max_value=500, value=20, key=f"xp_{s.id}")
            if st.button(f"Gain {xp_gain} XP", key=f"gain_{s.id}", use_container_width=True):
                new_lvl = add_skill_xp(s, xp_gain)
                leveled = add_xp(user.stats, int(xp_gain * 0.4))  # global xp gets 40%
                db.commit()
                if leveled:
                    st.balloons()
                    st.success("LEVEL UP! You gained stat points.")
                st.toast(f"{s.name} gained {xp_gain} XP → Lv {new_lvl}")
                st.rerun()

            if st.button(f"Delete {s.name}", key=f"del_{s.id}"):
                db.delete(s); db.commit(); st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

def page_quests(db, user: User):
    st.markdown("## <span class='neon'>Quests</span>", unsafe_allow_html=True)
    with st.expander("⚔️ Create Quest", expanded=True):
        title = st.text_input("Quest title", placeholder="Complete 30 minutes of cardio")
        kind = st.selectbox("Type", ["daily", "weekly", "urgent"])
        xp_reward = st.slider("XP reward", 5, 300, 40)
        penalty = st.slider("Penalty (XP loss)", 0, 150, 10)
        due = st.date_input("Due date", value=date.today())
        if st.button("Create Quest", use_container_width=True):
            if title.strip():
                q = Quest(user_id=user.id, title=title.strip(), kind=kind, xp_reward=xp_reward, penalty=penalty, due=due)
                db.add(q); db.commit(); st.success("Quest created."); st.rerun()
            else:
                st.error("Enter a title.")

    tabs = st.tabs(["Pending", "Completed", "All"])
    qsets = [
        db.query(Quest).filter(Quest.user_id==user.id, Quest.completed==False).order_by(Quest.due.asc()).all(),
        db.query(Quest).filter(Quest.user_id==user.id, Quest.completed==True).order_by(Quest.due.desc()).all(),
        db.query(Quest).filter(Quest.user_id==user.id).order_by(Quest.due.desc()).all()
    ]
    for tab, qs in zip(tabs, qsets):
        with tab:
            if not qs:
                st.info("Nothing here yet.")
            for q in qs:
                st.markdown("<div class='card'>", unsafe_allow_html=True)
                left, mid, right = st.columns([3,2,2])
                with left:
                    st.markdown(f"#### {q.title}  <span class='badge'>{q.kind.upper()}</span>", unsafe_allow_html=True)
                    st.caption(f"Due: {q.due.strftime('%a, %d %b %Y')}")
                    if date.today() > q.due and not q.completed:
                        st.markdown("⛔ <span class='warning'>OVERDUE</span>", unsafe_allow_html=True)
                with mid:
                    st.write(f"XP: **+{q.xp_reward}**")
                    st.write(f"Penalty: **-{q.penalty}**")
                with right:
                    if not q.completed:
                        if st.button("✅ Complete", key=f"done_{q.id}"):
                            q.completed = True
                            # give xp → to overall and a little to first skill if exists
                            user_has_skills = db.query(Skill).filter(Skill.user_id==user.id).first()
                            if user_has_skills:
                                add_skill_xp(user_has_skills, int(q.xp_reward * 0.6))
                            leveled = add_xp(user.stats, q.xp_reward)
                            db.commit()
                            if leveled:
                                st.balloons()
                                st.success("LEVEL UP! Stat points available.")
                            st.toast("Quest completed. XP awarded.")
                            st.rerun()
                    else:
                        st.markdown("<span class='success'>COMPLETED</span>", unsafe_allow_html=True)
                        if st.button("↩️ Undo", key=f"undo_{q.id}"):
                            q.completed = False
                            db.commit(); st.rerun()

                st.markdown("</div>", unsafe_allow_html=True)

def page_status(db, user: User):
    st.markdown("## <span class='neon'>STATUS</span>", unsafe_allow_html=True)
    s = user.stats
    need = xp_to_next_level(s.level)
    pct = int(100 * s.xp / max(1, need))
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    c1, c2 = st.columns([2,1])
    with c1:
        st.markdown(f"### {user.username}  •  <span class='rank'>{rank_from_level(s.level)}-RANK</span>", unsafe_allow_html=True)
        st.caption(f"LEVEL {s.level}")
        st.markdown(f"<div class='xpbar'><div style='width:{pct}%'></div></div>", unsafe_allow_html=True)
        st.caption(f"{s.xp} / {need} XP to next level")
    with c2:
        st.markdown("#### Points")
        st.write(f"Available: **{s.available_points}**")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("### Attributes")
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    a1,a2,a3,a4,a5,a6 = st.columns(6)
    for col, label, key in [(a1,"STR","str_"),(a2,"INT","int_"),(a3,"AGI","agi"),(a4,"VIT","vit"),(a5,"PER","per"),(a6,"MP","mp")]:
        with col:
            val = getattr(s, key)
            st.metric(label, val)
            if s.available_points>0 and st.button(f"+ {label}", key=f"inc_{label}"):
                setattr(s, key, val+1)
                s.available_points -= 1
                st.session_state["_upd"]=datetime.utcnow().timestamp()
                db.commit()
                st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

def page_settings(db, user: User):
    st.markdown("## <span class='neon'>Settings</span>", unsafe_allow_html=True)
    with st.expander("Profile"):
        new_name = st.text_input("Username", value=user.username)
        new_email = st.text_input("Email", value=user.email)
        if st.button("Save Profile"):
            if new_name and new_email:
                user.username = new_name; user.email = new_email
                db.commit(); st.success("Saved.")
    st.markdown("---")
    if st.button("🚪 Logout", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()

# ------------------------------
# ENTRY: AUTH SCREENS
# ------------------------------
def auth_screen():
    db = SessionLocal()
    st.markdown("### <span class='neon'>Sign In</span>", unsafe_allow_html=True)
    mode = st.segmented_control("Mode", options=["Login","Register"], default="Login")
    if mode == "Login":
        u = st.text_input("Email or username")
        p = st.text_input("Password", type="password")
        if st.button("Login", use_container_width=True):
            user = authenticate(db, u, p)
            if user:
                st.session_state.user_id = user.id
                st.rerun()
            else:
                st.error("Invalid credentials.")
    else:
        email = st.text_input("Email")
        username = st.text_input("Username")
        pw = st.text_input("Password", type="password")
        if st.button("Create account", use_container_width=True):
            user = create_user(db, email, username, pw)
            if user:
                st.success("Account created. You can log in now.")
            else:
                st.error("Email/Username already exists.")

# ------------------------------
# MAIN
# ------------------------------
def main():
    db = SessionLocal()
    user_id = st.session_state.get("user_id")
    if not user_id:
        auth_screen()
        return
    user = db.query(User).get(user_id)
    if not user:
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()

    nav = sidebar(user)

    st.markdown("## <span class='neon'>Solo Leveling: Self-Improvement</span>", unsafe_allow_html=True)
    st.caption("Complete quests, gain XP, assign stat points, and rise through the ranks.")

    if nav == "Dashboard": page_dashboard(db, user)
    elif nav == "Skills": page_skills(db, user)
    elif nav == "Quests": page_quests(db, user)
    elif nav == "Status": page_status(db, user)
    elif nav == "Settings / Logout": page_settings(db, user)

if __name__ == "__main__":
    main()
