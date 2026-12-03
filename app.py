import json
import random
import string
from pathlib import Path

import streamlit as st

DB_FILE = Path("data.json")
MAX_DEPOSIT = 10000

st.set_page_config(page_title="Simple Bank", page_icon="🏦", layout="centered")


# ----------------------------- Data layer ----------------------------- #
def load_data():
    try:
        return json.loads(DB_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_data(data):
    DB_FILE.write_text(json.dumps(data, indent=2))


def generate_account_no(existing):
    while True:
        chars = (
            random.choices(string.digits, k=3)
            + random.choices(string.ascii_letters, k=2)
            + random.choices("!@#$%^&*()_", k=1)
        )
        random.shuffle(chars)
        acc = "".join(chars)
        if all(u["accountNo"] != acc for u in existing):
            return acc


def find_user(data, account_no, pin):
    for u in data:
        if u["accountNo"] == account_no and str(u["pin"]) == str(pin):
            return u
    return None


# ----------------------------- Session state ----------------------------- #
if "account_no" not in st.session_state:
    st.session_state.account_no = None


def current_user(data):
    acc = st.session_state.account_no
    if not acc:
        return None
    for u in data:
        if u["accountNo"] == acc:
            return u
    st.session_state.account_no = None
    return None


# ----------------------------- Pages ----------------------------- #
def page_create_account():
    st.subheader("Create a new account")
    with st.form("create_form", clear_on_submit=False):
        name = st.text_input("Full name")
        age = st.number_input("Age", min_value=1, max_value=120, value=18, step=1)
        phone = st.text_input("Contact number (digits only)")
        email = st.text_input("Email")
        pin = st.text_input("4-digit PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Create account", use_container_width=True)

    if submitted:
        errors = []
        if not name.strip():
            errors.append("Name is required.")
        if age < 18:
            errors.append("You must be at least 18 years old.")
        if not phone.isdigit():
            errors.append("Contact number must contain digits only.")
        if "@" not in email or "." not in email:
            errors.append("Enter a valid email address.")
        if not (pin.isdigit() and len(pin) == 4):
            errors.append("PIN must be exactly 4 digits.")

        if errors:
            for e in errors:
                st.error(e)
            return

        data = load_data()
        info = {
            "name": name.strip(),
            "age": int(age),
            "Phone": int(phone),
            "email": email.strip(),
            "pin": int(pin),
            "accountNo": generate_account_no(data),
            "balance": 0,
        }
        data.append(info)
        save_data(data)
        st.success("Account created successfully! 🎉")
        st.info(f"Your account number is **{info['accountNo']}** — save it, you need it to log in.")
        st.code(info["accountNo"])


def page_login():
    st.subheader("Login")
    with st.form("login_form"):
        acc = st.text_input("Account number")
        pin = st.text_input("PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Login", use_container_width=True)

    if submitted:
        user = find_user(load_data(), acc.strip(), pin.strip())
        if user:
            st.session_state.account_no = user["accountNo"]
            st.rerun()
        else:
            st.error("Invalid account number or PIN.")


def tab_details(user):
    c1, c2 = st.columns(2)
    c1.metric("Balance", f"₹ {user['balance']:,}")
    c2.metric("Account No.", user["accountNo"])
    st.divider()
    st.write(f"**Name:** {user['name']}")
    st.write(f"**Age:** {user['age']}")
    st.write(f"**Phone:** {user['Phone']}")
    st.write(f"**Email:** {user['email']}")


def tab_deposit(user, data):
    with st.form("deposit_form", clear_on_submit=True):
        amount = st.number_input(
            f"Amount to deposit (max ₹{MAX_DEPOSIT:,})", min_value=0, step=100
        )
        ok = st.form_submit_button("Deposit", use_container_width=True)
    if ok:
        if amount <= 0:
            st.error("Enter an amount greater than 0.")
        elif amount > MAX_DEPOSIT:
            st.error(f"Sorry, the maximum deposit is ₹{MAX_DEPOSIT:,}.")
        else:
            user["balance"] += int(amount)
            save_data(data)
            st.session_state.flash = f"₹{int(amount):,} deposited successfully."
            st.rerun()


def tab_withdraw(user, data):
    with st.form("withdraw_form", clear_on_submit=True):
        amount = st.number_input("Amount to withdraw", min_value=0, step=100)
        ok = st.form_submit_button("Withdraw", use_container_width=True)
    if ok:
        if amount <= 0:
            st.error("Enter an amount greater than 0.")
        elif amount > user["balance"]:
            st.error("Insufficient funds.")
        else:
            user["balance"] -= int(amount)
            save_data(data)
            st.session_state.flash = f"₹{int(amount):,} withdrawn successfully."
            st.rerun()


def tab_update(user, data):
    st.caption("Leave a field empty to keep it unchanged. Account number and balance can't be changed.")
    with st.form("update_form"):
        name = st.text_input("New name", placeholder=user["name"])
        age = st.text_input("New age", placeholder=str(user["age"]))
        email = st.text_input("New email", placeholder=user["email"])
        phone = st.text_input("New contact", placeholder=str(user["Phone"]))
        pin = st.text_input("New PIN", type="password", max_chars=4)
        ok = st.form_submit_button("Update details", use_container_width=True)

    if ok:
        errors = []
        if age and not (age.isdigit() and int(age) >= 18):
            errors.append("Age must be a number, 18 or above.")
        if phone and not phone.isdigit():
            errors.append("Contact must contain digits only.")
        if pin and not (pin.isdigit() and len(pin) == 4):
            errors.append("PIN must be exactly 4 digits.")
        if email and ("@" not in email or "." not in email):
            errors.append("Enter a valid email.")
        if errors:
            for e in errors:
                st.error(e)
            return

        if name.strip():
            user["name"] = name.strip()
        if age:
            user["age"] = int(age)
        if email.strip():
            user["email"] = email.strip()
        if phone:
            user["Phone"] = int(phone)
        if pin:
            user["pin"] = int(pin)
        save_data(data)
        st.session_state.flash = "Details updated successfully."
        st.rerun()


def tab_delete(user, data):
    st.warning("This permanently deletes your account. This cannot be undone.")
    confirm = st.checkbox("I understand and want to delete my account")
    if st.button("Delete my account", type="primary", disabled=not confirm):
        data.remove(user)
        save_data(data)
        st.session_state.account_no = None
        st.success("Account deleted.")
        st.rerun()


def page_dashboard(user, data):
    st.subheader(f"Welcome, {user['name']} 👋")
    flash = st.session_state.pop("flash", None)
    if flash:
        st.success(flash)
    tabs = st.tabs(["📋 Details", "➕ Deposit", "➖ Withdraw", "✏️ Update", "🗑️ Delete"])
    with tabs[0]:
        tab_details(user)
    with tabs[1]:
        tab_deposit(user, data)
    with tabs[2]:
        tab_withdraw(user, data)
    with tabs[3]:
        tab_update(user, data)
    with tabs[4]:
        tab_delete(user, data)


# ----------------------------- Main ----------------------------- #
st.title("🏦 Simple Bank")
st.caption("A demo banking app built with Python & Streamlit. Not a real bank — don't enter real data!")

data = load_data()
user = current_user(data)

if user:
    with st.sidebar:
        st.write(f"Logged in as **{user['name']}**")
        if st.button("Logout", use_container_width=True):
            st.session_state.account_no = None
            st.rerun()
    page_dashboard(user, data)
else:
    tab_login, tab_create = st.tabs(["🔐 Login", "🆕 Create account"])
    with tab_login:
        page_login()
    with tab_create:
        page_create_account()