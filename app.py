import html
import json
import random
import string

import streamlit as st

DB_FILE = "data.json"
MAX_DEPOSIT = 10000

INK = "#1B2B34"
PAPER = "#F4F5F2"
TEAL = "#0E7C66"
TEAL_DARK = "#0A5E4D"
RED = "#B42318"
MUTED = "#667780"
LINE = "#D9DEDB"


# =====================================================
#  Bank logic (same data format as your original file)
# =====================================================
class Bank:
    def __init__(self, path=DB_FILE):
        self.path = path
        self.data = []
        self.load_error = None
        try:
            with open(self.path, "r") as fs:
                self.data = json.loads(fs.read())
        except FileNotFoundError:
            pass
        except Exception as err:
            self.load_error = str(err)

    def save(self):
        with open(self.path, "w") as fs:
            fs.write(json.dumps(self.data))

    def find_by_number(self, account_no):
        for acc in self.data:
            if acc["accountNo."] == account_no:
                return acc
        return None

    def find_user(self, account_no, pin):
        acc = self.find_by_number(account_no)
        return acc if acc and acc["pin"] == pin else None

    def generate_account_no(self):
        while True:
            chars = (
                random.choices(string.digits, k=3)
                + random.choices(string.ascii_letters, k=2)
                + random.choices("!@#$%^&*()", k=2)
            )
            random.shuffle(chars)
            number = "".join(chars)
            if not self.find_by_number(number):
                return number


# =====================================================
#  Styling
# =====================================================
def inject_css():
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"], .stApp {{
            font-family: 'Manrope', 'Segoe UI', sans-serif;
        }}
        .stApp {{ background: {PAPER}; }}
        #MainMenu, footer {{ visibility: hidden; }}
        .block-container {{ max-width: 760px; padding-top: 2.5rem; }}

        /* sidebar */
        [data-testid="stSidebar"] {{ background: {INK}; }}
        [data-testid="stSidebar"] * {{ color: #DCE5E8; }}
        [data-testid="stSidebar"] h1 {{ color: #FFFFFF; font-size: 1.5rem; font-weight: 800; }}
        [data-testid="stSidebar"] label p {{ font-size: 1rem; }}

        /* page header */
        .page-title {{ color: {INK}; font-size: 2rem; font-weight: 800; margin: 0; }}
        .page-hint  {{ color: {MUTED}; margin: .25rem 0 1.4rem 0; }}

        /* forms as cards */
        [data-testid="stForm"] {{
            background: #FFFFFF;
            border: 1px solid {LINE};
            border-radius: 10px;
            padding: 1.5rem 1.5rem .75rem 1.5rem;
        }}

        /* primary buttons */
        .stButton > button[kind="primaryFormSubmit"],
        .stButton > button[kind="primary"],
        [data-testid="stBaseButton-primaryFormSubmit"],
        [data-testid="stBaseButton-primary"] {{
            background: {TEAL}; border: none; color: #fff;
            font-weight: 700; padding: .55rem 1.4rem; border-radius: 8px;
        }}
        .stButton > button[kind="primaryFormSubmit"]:hover,
        [data-testid="stBaseButton-primaryFormSubmit"]:hover {{
            background: {TEAL_DARK}; color: #fff;
        }}

        /* account card */
        .acct-card {{
            background: {INK}; color: #fff; border-radius: 12px;
            padding: 1.5rem 1.7rem; margin-bottom: 1rem;
        }}
        .acct-card .name {{ font-size: 1.1rem; opacity: .8; }}
        .acct-card .bal  {{ font-size: 2.4rem; font-weight: 800; line-height: 1.2; }}
        .acct-card .lbl  {{ font-size: .8rem; opacity: .65; }}
        .info-box {{
            background: #fff; border: 1px solid {LINE};
            border-radius: 10px; padding: .4rem 1.4rem;
        }}
        .row {{
            display: flex; justify-content: space-between;
            padding: .7rem 0; border-bottom: 1px solid {LINE};
        }}
        .row:last-child {{ border-bottom: none; }}
        .row .k {{ color: {MUTED}; }}
        .row .v {{ color: {INK}; font-weight: 700; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(title, hint):
    st.markdown(
        f'<p class="page-title">{html.escape(title)}</p>'
        f'<p class="page-hint">{html.escape(hint)}</p>',
        unsafe_allow_html=True,
    )


def login_fields(prefix):
    acc = st.text_input("Account number", key=f"{prefix}_acc").strip()
    pin = st.text_input("4-digit PIN", type="password", max_chars=4, key=f"{prefix}_pin").strip()
    return acc, pin


def authenticate(bank, acc, pin):
    """Return the account dict, or show an error and return None."""
    if not acc or not pin:
        st.error("Enter your account number and PIN.")
        return None
    if not pin.isdigit():
        st.error("PIN must be 4 digits.")
        return None
    user = bank.find_user(acc, int(pin))
    if user is None:
        st.error("No account matches that account number and PIN.")
    return user


def render_details(user):
    st.markdown(
        f"""
        <div class="acct-card">
            <div class="name">{html.escape(str(user['name']))}</div>
            <div class="lbl">Balance</div>
            <div class="bal">{user['balance']:,}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Account number (use the copy icon on the right)")
    st.code(user["accountNo."], language=None)

    rows = [
        ("Age", user["age"]),
        ("Contact", user["contact"]),
        ("Email", user["email"]),
        ("PIN", "••••"),
    ]
    body = "".join(
        f'<div class="row"><span class="k">{k}</span>'
        f'<span class="v">{html.escape(str(v))}</span></div>'
        for k, v in rows
    )
    st.markdown(f'<div class="info-box">{body}</div>', unsafe_allow_html=True)


# =====================================================
#  Pages
# =====================================================
def page_create(bank):
    page_header("Create account", "You must be 18 or older. Your account number is generated for you.")

    with st.form("create"):
        name = st.text_input("Full name").strip()
        c1, c2 = st.columns(2)
        age = c1.number_input("Age", min_value=0, max_value=120, value=18, step=1)
        contact = c2.text_input("Contact number (10 digits)").strip()
        email = st.text_input("Email address").strip()
        pin = st.text_input("Choose a 4-digit PIN", type="password", max_chars=4).strip()
        submitted = st.form_submit_button("Create account", type="primary")

    if not submitted:
        return
    if not name:
        return st.error("Enter your name.")
    if age < 18:
        return st.error("You must be at least 18 to open an account.")
    if not (contact.isdigit() and len(contact) == 10):
        return st.error("Contact number must be 10 digits.")
    if "@" not in email or "." not in email:
        return st.error("Enter a valid email address.")
    if not (pin.isdigit() and len(pin) == 4):
        return st.error("PIN must be exactly 4 digits.")

    info = {
        "name": name,
        "age": int(age),
        "contact": int(contact),
        "email": email,
        "pin": int(pin),
        "accountNo.": bank.generate_account_no(),
        "balance": 0,
    }
    bank.data.append(info)
    bank.save()
    st.success("Account created. Save your account number: you need it to sign in.")
    render_details(info)


def page_deposit(bank):
    page_header("Deposit money", f"You can deposit up to {MAX_DEPOSIT:,} at a time.")

    with st.form("deposit"):
        acc, pin = login_fields("dep")
        amount = st.number_input("Amount", min_value=0, step=100, value=0)
        submitted = st.form_submit_button("Deposit", type="primary")

    if not submitted:
        return
    user = authenticate(bank, acc, pin)
    if not user:
        return
    if amount <= 0:
        return st.error("Enter an amount greater than 0.")
    if amount > MAX_DEPOSIT:
        return st.error(f"The most you can deposit at once is {MAX_DEPOSIT:,}.")

    user["balance"] += int(amount)
    bank.save()
    st.success(f"Deposited {int(amount):,}.")
    st.metric("New balance", f"{user['balance']:,}")


def page_withdraw(bank):
    page_header("Withdraw money", "You can withdraw up to your current balance.")

    with st.form("withdraw"):
        acc, pin = login_fields("wd")
        amount = st.number_input("Amount", min_value=0, step=100, value=0)
        submitted = st.form_submit_button("Withdraw", type="primary")

    if not submitted:
        return
    user = authenticate(bank, acc, pin)
    if not user:
        return
    if amount <= 0:
        return st.error("Enter an amount greater than 0.")
    if amount > user["balance"]:
        return st.error(f"Insufficient funds. Your balance is {user['balance']:,}.")

    user["balance"] -= int(amount)
    bank.save()
    st.success(f"Withdrew {int(amount):,}.")
    st.metric("New balance", f"{user['balance']:,}")


def page_details(bank):
    page_header("View details", "Sign in to see your account information.")

    with st.form("details"):
        acc, pin = login_fields("det")
        submitted = st.form_submit_button("Show details", type="primary")

    if not submitted:
        return
    user = authenticate(bank, acc, pin)
    if user:
        render_details(user)


def page_update(bank):
    page_header(
        "Update details",
        "Leave a field empty to keep it as it is. Account number and balance can't be changed.",
    )

    with st.form("update"):
        acc, pin = login_fields("upd")
        st.divider()
        name = st.text_input("New name").strip()
        c1, c2 = st.columns(2)
        age = c1.text_input("New age").strip()
        contact = c2.text_input("New contact (10 digits)").strip()
        email = st.text_input("New email").strip()
        new_pin = st.text_input("New PIN", type="password", max_chars=4).strip()
        submitted = st.form_submit_button("Save changes", type="primary")

    if not submitted:
        return
    user = authenticate(bank, acc, pin)
    if not user:
        return

    if age and (not age.isdigit() or int(age) < 18):
        return st.error("Age must be a number, 18 or older.")
    if contact and not (contact.isdigit() and len(contact) == 10):
        return st.error("Contact number must be 10 digits.")
    if email and ("@" not in email or "." not in email):
        return st.error("Enter a valid email address.")
    if new_pin and not (new_pin.isdigit() and len(new_pin) == 4):
        return st.error("New PIN must be exactly 4 digits.")
    if not any([name, age, contact, email, new_pin]):
        return st.error("Nothing to update. Fill in at least one field.")

    if name:
        user["name"] = name
    if age:
        user["age"] = int(age)
    if contact:
        user["contact"] = int(contact)
    if email:
        user["email"] = email
    if new_pin:
        user["pin"] = int(new_pin)

    bank.save()
    st.success("Details updated.")
    render_details(user)


def page_delete(bank):
    page_header("Delete account", "This permanently removes your account and its balance.")

    with st.form("delete"):
        acc, pin = login_fields("del")
        confirm = st.checkbox("I understand this can't be undone")
        submitted = st.form_submit_button("Delete account", type="primary")

    if not submitted:
        return
    user = authenticate(bank, acc, pin)
    if not user:
        return
    if not confirm:
        return st.warning("Tick the confirmation box to delete your account.")

    bank.data.remove(user)
    bank.save()
    st.success("Account deleted.")


# =====================================================
#  App
# =====================================================
PAGES = {
    "Create account": page_create,
    "Deposit money": page_deposit,
    "Withdraw money": page_withdraw,
    "View details": page_details,
    "Update details": page_update,
    "Delete account": page_delete,
}


def main():
    st.set_page_config(page_title="Bank Manager", page_icon="🏦", layout="centered")
    inject_css()

    bank = Bank()  # re-read from disk on every interaction, so data is never stale

    with st.sidebar:
        st.title("Bank Manager")
        choice = st.radio("Menu", list(PAGES), label_visibility="collapsed")
        st.caption(f"{len(bank.data)} account(s) on file")

    if bank.load_error:
        st.warning(
            f"{DB_FILE} could not be read, so the app started empty. "
            f"Saving will overwrite that file.\n\n{bank.load_error}"
        )

    PAGES[choice](bank)


main()