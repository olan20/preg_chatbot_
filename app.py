import streamlit as st
from datetime import date, timedelta
import random
import db

st.set_page_config(page_title="Pregnancy Chatbot", layout="centered")

db.init_db()

# Helper functions
def calculate_edd(lmp: date) -> date:
    return lmp + timedelta(days=280)

def gestational_age(lmp: date):
    days = (date.today() - lmp).days
    return days // 7, days % 7

def anc_schedule(lmp: date):
    contact_weeks = [12, 20, 26, 30, 34, 36, 38, 40]
    return [(i + 1, w, lmp + timedelta(weeks=w)) for i, w in enumerate(contact_weeks)]

def save_reminders(name, anc_dates):
    """Store ANC reminders for the user."""
    db.save_reminders(name, anc_dates)
    st.session_state.user["anc_reminders"] = anc_dates

def get_upcoming_reminders(anc_dates):
    """Return the next upcoming ANC visit date."""
    today = date.today()
    upcoming = [d for d in anc_dates if d >= today]
    return upcoming[0] if upcoming else None

# Session state 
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

# UI header 
st.title("Welcome to your Personal Pregnancy Chatbot")
st.caption("A friendly assistant to help track your pregnancy journey — due dates, ANC reminders, and safe-care tips.")

# show previous conversation
for speaker, msg in st.session_state.messages:
    st.chat_message(speaker).markdown(msg)

# Initial greeting 
if st.session_state.step == "ask_name" and not st.session_state.messages:
    bot("Hello Future Mum! I’m your pregnancy assistant. What’s your name?")

# Chat input field 
prompt = st.chat_input("Type your answer here...")

if prompt:
    user(prompt)
    step = st.session_state.step

    # Step 1: Get name 
    if step == "ask_name":
        name = prompt.strip().title()
        st.session_state.user["name"] = name
        bot(f"Nice to meet you, **{name}**! How old are you (in years)?")
        st.session_state.step = "ask_age"

    # Step 2: Get age 
    elif step == "ask_age":
        try:
            age = int(prompt.strip())
            st.session_state.user["age"] = age
            bot("Got it! Please enter the first day of your last menstrual period in YYYY-MM-DD format.")
            st.session_state.step = "ask_lmp"
        except ValueError:
            bot("Please enter your age as a number (e.g., 28).")

    # Step 3: Get LMP 
    elif step == "ask_lmp":
        try:
            lmp = date.fromisoformat(prompt.strip())
            st.session_state.user["lmp"] = lmp
            edd = calculate_edd(lmp)
            st.session_state.user["edd"] = edd

            # Generate ANC dates and save 
            anc_dates = [dte for _, _, dte in anc_schedule(lmp)]
            db.save_user(st.session_state.user["name"], st.session_state.user["age"], str(lmp), str(edd))
            db.save_reminders(st.session_state.user["name"], anc_dates)

            # Confirm to user
            w, d = gestational_age(lmp)
            bot(f"Thanks! Based on your LMP **{lmp}**, your **Expected Date of Delivery (EDD)** is **{edd}**.")
            bot(f"That means you’re approximately **{w} weeks and {d} days pregnant. How exciting!!**")

            # Confirmation message about saved ANC reminders
            bot(f"I’ve also saved your **8 antenatal care (ANC)** visit dates.")
            bot("Here’s your schedule summary:")
            for i, dte in enumerate(anc_dates, start=1):
                bot(f"**Visit {i}:** {dte}")
            
            bot("You can always type **`reminder`** later to view or check your upcoming visits!")

            # Proceed to next question
            bot("Have you registered for antenatal care yet? (yes/no)")
            st.session_state.step = "ask_anc_registration"

        except ValueError:
            bot("Please enter your LMP in the correct format, e.g., 2025-01-14.")

    # Step 4: Ask if registered for ANC 
    elif step == "ask_anc_registration":
        answer = prompt.strip().lower()
        if answer == "yes":
            bot("Good job, mum! Staying consistent with your antenatal visits is very important.")
            # Go to menu
            bot("""Now choose what you’d like to explore:
- `reminder` — ANC visit reminders  
- `who` — WHO antenatal contacts  
- `danger` — Danger signs  
- `tips` — Nutrition & exercise  
- `faq` — Common questions  
- `motivate` — Encouragement""")
            st.session_state.step = "menu"
        elif answer == "no":
            bot("That’s okay, mum! Let’s help you find a nearby hospital. What state do you live in? (Lagos, Abuja, Kano, or Portharcourt)")
            st.session_state.step = "ask_state"
        else:
            bot("Please reply with 'yes' or 'no'.")

    # Step 5: Ask state and suggest hospitals 
    elif step == "ask_state":
        state = prompt.strip().lower()
        hospitals = {
            "lagos": [
                "Lagos Island Maternity Hospital, Lagos Island",
                "LUTH (Lagos University Teaching Hospital), Idi-Araba"
            ],
            "abuja": [
                "National Hospital Abuja, Central Area",
                "Garki Hospital, Area 3"
            ],
            "kano": [
                "Murtala Muhammad Specialist Hospital, Kano",
                "Aminu Kano Teaching Hospital, Kano"
            ],
            "portharcourt": [
                "Rivers State University Teaching Hospital, Port Harcourt",
                "Military Hospital, Port Harcourt"
            ]
        }

        if state in hospitals:
            bot(f"Here are two hospitals in **{state.title()}** where you can register for antenatal care:")
            for h in hospitals[state]:
                bot(f"- {h}")
            bot("Please try to register soon, mum. Regular antenatal care helps keep both you and your baby healthy!")
            # Go back to menu
            bot("""Now choose what you’d like to explore:
- `reminder` — ANC visit reminders  
- `who` — WHO antenatal contacts  
- `danger` — Danger signs  
- `tips` — Nutrition & exercise  
- `faq` — Common questions  
- `motivate` — Encouragement""")
            st.session_state.step = "menu"
        else:
            bot("Sorry, I currently only have hospital info for Lagos, Abuja, Kano, and Portharcourt. Please type one of those states.")

    # Step 6: Menu 
    elif step == "menu":
        choice = prompt.strip().lower()

        if choice == "reminder":
            bot("Here’s your personalized ANC schedule:")

            # Get ANC reminder dates from database instead of session_state
            reminders = db.get_reminders(st.session_state.user["name"])
            if not reminders:
                bot("Hmm... I couldn’t find your reminder records. Try entering your LMP again so I can save them.")
                st.session_state.step = "ask_lmp"
            else:
                today = date.today()
                upcoming_visits = []

                for visit_number, anc_date_str, status in reminders:
                    anc_date = date.fromisoformat(anc_date_str)
                    remaining_days = (anc_date - today).days

                    if remaining_days > 0:
                        upcoming_visits.append(anc_date)
                        status_text = f"Upcoming — {remaining_days} days left"
                    elif remaining_days == 0:
                        status_text = "Today — Your ANC visit is due!"
                    else:
                        status_text = "Passed"

                    bot(f"**Visit {visit_number}:** {anc_date} ({status_text})")

                if upcoming_visits:
                    next_visit = min(upcoming_visits)
                    bot(f"Your **next ANC visit** is on **{next_visit}** — mark your calendar, mum!")
                else:
                    bot("You’ve completed all your scheduled ANC visits! Amazing job, mum!")

            bot("_WHO recommends 8 antenatal contacts for a positive pregnancy experience._")

        elif choice == "who":
            bot("""**WHO’s 8 Antenatal Contacts**
First contact — ≤12 weeks 
Second contact — 20 weeks 
Third contact — 26 weeks  
Fourth contact — 30 weeks  
Fifth contact — 34 weeks  
Sixth contact — 36 weeks  
Seventh contact — 38 weeks  
Eighth contact — 40 weeks
""")

        elif choice == "danger":
            bot("""**Danger Signs**
- Heavy bleeding  
- Severe headache or vision changes  
- Swelling of face/hands  
- Fever or chills  
- No fetal movement  
- Severe abdominal pain  
- Difficulty breathing""")

        elif choice == "tips":
            bot("""**Nutrition & Exercise**
- Eat balanced meals with beans, fish, fruits, and veggies.  
- Take iron + folic acid daily.  
- Stay hydrated; avoid alcohol.  
- Gentle walks 20–30 min most days.  
- Rest well and stop if dizzy or in pain.""")

        elif choice == "faq":
            bot("""**FAQs**
**Start ANC?** — As soon as pregnancy is confirmed.  
**Supplements?** — Iron + folic acid.  
**Herbs?** — Ask your provider.  
**Go to hospital when?** — Labour pains, water breaks, heavy bleeding, or reduced movement.""")

        elif choice == "motivate":
            bot(random.choice([
                "You’re doing great! Each day brings you closer to meeting your baby.",
                "Keep up your appointments — you’re taking wonderful care of yourself.",
                "Stay positive; your strength grows with your baby.",
                "Every healthy choice matters — you’re amazing!"
            ]))
        else:
            bot("I didn’t understand. Type one of: `reminder`, `who`, `danger`, `tips`, `faq`, or `motivate`.")

# Footer
st.markdown("---")
st.caption("This chatbot offers general guidance and is not a substitute for medical care. Visit a clinic for any concerns.")
