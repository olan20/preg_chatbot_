import streamlit as st
from datetime import date, timedelta
import random
import db

st.set_page_config(page_title=" Pregnancy Chatbot", layout="centered")

db.init_db()

# === Helper functions ===
def calculate_edd(lmp: date) -> date:
    return lmp + timedelta(days=280)

def gestational_age(lmp: date):
    days = (date.today() - lmp).days
    return days // 7, days % 7

def anc_schedule(lmp: date):
    contact_weeks = [12, 20, 26, 30, 34, 36, 38, 40]
    return [(i + 1, w, lmp + timedelta(weeks=w)) for i, w in enumerate(contact_weeks)]

# === Session state ===
if "step" not in st.session_state:
    st.session_state.step = "ask_name"
if "user" not in st.session_state:
    st.session_state.user = {}
if "messages" not in st.session_state:
    st.session_state.messages = []

def bot(text):
    st.session_state.messages.append(("assistant", text))
    st.chat_message("assistant").markdown(text)

def user(text):
    st.session_state.messages.append(("user", text))
    st.chat_message("user").markdown(text)

# === UI header ===
st.title(" Welcome to your Personal Pregnancy Chatbot")
st.caption("A friendly assistant to help track your pregnancy journey — due dates, ANC reminders, and safe-care tips 💛.")

# show previous conversation
for speaker, msg in st.session_state.messages:
    st.chat_message(speaker).markdown(msg)

# === Initial greeting ===
if st.session_state.step == "ask_name" and not st.session_state.messages:
    bot("Hello Future Mum👋! I’m your pregnancy assistant. What’s your name?")

# === Chat input field ===
prompt = st.chat_input("Type your answer here...")

if prompt:
    user(prompt)
    step = st.session_state.step

    # --- Step 1: Get name ---
    if step == "ask_name":
        name = prompt.strip().title()
        st.session_state.user["name"] = name
        bot(f"Nice to meet you, **{name}**! How old are you (in years)?")
        st.session_state.step = "ask_age"

    # --- Step 2: Get age ---
    elif step == "ask_age":
        try:
            age = int(prompt.strip())
            st.session_state.user["age"] = age
            bot("Got it! Please enter the first day of your last menstrual period in YYYY-MM-DD format.")
            st.session_state.step = "ask_lmp"
        except ValueError:
            bot("Please enter your age as a number (e.g., 28).")

    # --- Step 3: Get LMP ---
    elif step == "ask_lmp":
        try:
            lmp = date.fromisoformat(prompt.strip())
            st.session_state.user["lmp"] = lmp
            edd = calculate_edd(lmp)
            st.session_state.user["edd"] = edd
            db.save_user(st.session_state.user["name"], st.session_state.user["age"], str(lmp), str(edd))

            w, d = gestational_age(lmp)
            bot(f"Thanks! Based on your LMP **{lmp}**, your **Expected Date of Delivery ** is **{edd}**.")
            bot(f"That means you’re approximately **{w} weeks and {d} days pregnant. How exciting!!**")
            bot("""Now choose what you’d like to explore:
- `reminder` — ANC visit reminders  
- `who` — WHO antenatal contacts  
- `danger` — Danger signs  
- `tips` — Nutrition & exercise  
- `faq` — Common questions  
- `motivate` — Encouragement""")
            st.session_state.step = "menu"
        except ValueError:
            bot("Please enter your LMP in the correct format, e.g., 2025-01-14.")

    # --- Step 4: Menu ---
    elif step == "menu":
        choice = prompt.strip().lower()
        if choice == "reminder":
            bot("Here’s your personalized ANC schedule 🗓️:")
            for i, w, dte in anc_schedule(st.session_state.user["lmp"]):
                status = "✅ upcoming" if dte >= date.today() else "⚠️ passed"
                bot(f"**Contact {i}:** around {w} weeks → {dte} ({status})")
            bot("_WHO recommends 8 antenatal contacts for a positive pregnancy experience._")

        elif choice == "who":
            bot("""🌍 **WHO’s 8 Antenatal Contacts**
1️⃣ ≤12 wks 2️⃣ 20 wks 3️⃣ 26 wks 4️⃣ 30 wks  
5️⃣ 34 wks 6️⃣ 36 wks 7️⃣ 38 wks 8️⃣ 40 wks""")

        elif choice == "danger":
            bot("""⚠️ **Danger Signs**
- Heavy bleeding  
- Severe headache or vision changes  
- Swelling of face/hands  
- Fever or chills  
- No fetal movement  
- Severe abdominal pain  
- Difficulty breathing""")

        elif choice == "tips":
            bot("""🥗 **Nutrition & Exercise**
- Eat balanced meals with beans, fish, fruits, and veggies.  
- Take iron + folic acid daily.  
- Stay hydrated; avoid alcohol.  
- Gentle walks 20–30 min most days.  
- Rest well and stop if dizzy or in pain.""")

        elif choice == "faq":
            bot("""💬 **FAQs**
**Start ANC?** — As soon as pregnancy is confirmed.  
**Supplements?** — Iron + folic acid.  
**Herbs?** — Ask your provider.  
**Go to hospital when?** — Labour pains, water breaks, heavy bleeding, or reduced movement.""")

        elif choice == "motivate":
            bot(random.choice([
                "💛 You’re doing great! Each day brings you closer to meeting your baby.",
                "🌸 Keep up your appointments — you’re taking wonderful care of yourself.",
                "🌼 Stay positive; your strength grows with your baby.",
                "💪 Every healthy choice matters — you’re amazing!"
            ]))
        else:
            bot("I didn’t understand. Type one of: `reminder`, `who`, `danger`, `tips`, `faq`, or `motivate`.")

# === Footer ===
st.markdown("---")
st.caption("🤍 This chatbot offers general guidance and is not a substitute for medical care. Visit a clinic for any concerns.")
