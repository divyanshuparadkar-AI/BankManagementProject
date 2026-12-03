import json
import random
import string
import tkinter as tk
from tkinter import ttk, messagebox

DB_FILE = "data.json"
MAX_DEPOSIT = 10000

# ---------- palette & fonts ----------
INK = "#1B2B34"       # sidebar / headings
PAPER = "#F4F5F2"     # main background
CARD = "#FFFFFF"
TEAL = "#0E7C66"      # primary action
TEAL_DARK = "#0A5E4D"
RED = "#B42318"
MUTED = "#667780"
LINE = "#D9DEDB"
FONT = "Segoe UI"


# =====================================================
#  Bank logic (same data format as your original file)
# =====================================================
class Bank:
    def __init__(self, path=DB_FILE):
        self.path = path
        self.data = []
        self.load_error = None
        self.load()

    def load(self):
        try:
            with open(self.path, "r") as fs:
                self.data = json.loads(fs.read())
        except FileNotFoundError:
            self.data = []
        except Exception as err:
            self.data = []
            self.load_error = str(err)

    def save(self):
        with open(self.path, "w") as fs:
            fs.write(json.dumps(self.data))

    def generate_account_no(self):
        while True:
            digits = random.choices(string.digits, k=3)
            alpha = random.choices(string.ascii_letters, k=2)
            special = random.choices("!@#$%^&*()", k=2)
            chars = digits + alpha + special
            random.shuffle(chars)
            number = "".join(chars)
            if not self.find_by_number(number):
                return number

    def find_by_number(self, account_no):
        for acc in self.data:
            if acc["accountNo."] == account_no:
                return acc
        return None

    def find_user(self, account_no, pin):
        acc = self.find_by_number(account_no)
        if acc and acc["pin"] == pin:
            return acc
        return None


# =====================================================
#  GUI
# =====================================================
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.bank = Bank()
        self.title("Bank Manager")
        self.geometry("940x700")
        self.minsize(820, 640)
        self.configure(bg=PAPER)

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TEntry", padding=6, fieldbackground=CARD)

        self._build_sidebar()

        self.content = tk.Frame(self, bg=PAPER, padx=40, pady=32)
        self.content.pack(side="left", fill="both", expand=True)

        self.status_lbl = None
        self.nav_buttons = {}
        self._build_nav()
        self.show("create")

        if self.bank.load_error:
            messagebox.showwarning(
                "Could not read data file",
                f"{DB_FILE} could not be read, so the app started empty.\n\n"
                f"{self.bank.load_error}\n\n"
                "Saving will overwrite that file.",
            )

    # ---------- layout ----------
    def _build_sidebar(self):
        self.sidebar = tk.Frame(self, bg=INK, width=230)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        tk.Label(
            self.sidebar, text="Bank Manager", bg=INK, fg="white",
            font=(FONT, 17, "bold"), anchor="w", padx=22, pady=26,
        ).pack(fill="x")

    def _build_nav(self):
        items = [
            ("create", "Create account"),
            ("deposit", "Deposit money"),
            ("withdraw", "Withdraw money"),
            ("details", "View details"),
            ("update", "Update details"),
            ("delete", "Delete account"),
        ]
        for key, label in items:
            btn = tk.Button(
                self.sidebar, text=label, anchor="w", bd=0, relief="flat",
                bg=INK, fg="#C9D4D8", activebackground="#27414D",
                activeforeground="white", font=(FONT, 11), padx=22, pady=11,
                cursor="hand2", command=lambda k=key: self.show(k),
            )
            btn.pack(fill="x")
            self.nav_buttons[key] = btn

    def show(self, key):
        for k, b in self.nav_buttons.items():
            active = k == key
            b.configure(bg="#27414D" if active else INK,
                        fg="white" if active else "#C9D4D8")
        {
            "create": self.view_create,
            "deposit": self.view_deposit,
            "withdraw": self.view_withdraw,
            "details": self.view_details,
            "update": self.view_update,
            "delete": self.view_delete,
        }[key]()

    # ---------- helpers ----------
    def _clear(self):
        for w in self.content.winfo_children():
            w.destroy()
        self.status_lbl = None

    def _header(self, title, hint):
        tk.Label(self.content, text=title, bg=PAPER, fg=INK,
                 font=(FONT, 22, "bold")).pack(anchor="w")
        tk.Label(self.content, text=hint, bg=PAPER, fg=MUTED,
                 font=(FONT, 11), wraplength=560, justify="left"
                 ).pack(anchor="w", pady=(4, 18))

    def _form(self, title, hint, fields, button_text, action, danger=False):
        """fields: list of (key, label, secret). Returns dict of Entry widgets."""
        self._clear()
        self._header(title, hint)

        card = tk.Frame(self.content, bg=CARD, padx=24, pady=20,
                        highlightbackground=LINE, highlightthickness=1)
        card.pack(anchor="w", fill="x")
        card.columnconfigure(1, weight=1)

        entries = {}
        for row, (key, label, secret) in enumerate(fields):
            tk.Label(card, text=label, bg=CARD, fg=INK, font=(FONT, 10),
                     anchor="w", width=20).grid(row=row, column=0, sticky="w", pady=6)
            entry = ttk.Entry(card, show="•" if secret else "", width=36,
                              font=(FONT, 11))
            entry.grid(row=row, column=1, sticky="ew", pady=6)
            entry.bind("<Return>", lambda _e: action(entries))
            entries[key] = entry

        first = next(iter(entries.values()))
        first.focus_set()

        color = RED if danger else TEAL
        tk.Button(
            self.content, text=button_text, bg=color, fg="white",
            activebackground=TEAL_DARK if not danger else "#8A1A11",
            activeforeground="white", bd=0, relief="flat",
            font=(FONT, 11, "bold"), padx=22, pady=10, cursor="hand2",
            command=lambda: action(entries),
        ).pack(anchor="w", pady=(18, 8))

        self.status_lbl = tk.Label(self.content, text="", bg=PAPER,
                                   font=(FONT, 11), wraplength=560,
                                   justify="left")
        self.status_lbl.pack(anchor="w")
        return entries

    def _status(self, message, ok=False):
        if self.status_lbl is not None:
            self.status_lbl.configure(text=message, fg=TEAL if ok else RED)

    @staticmethod
    def _val(entries, key):
        return entries[key].get().strip()

    @staticmethod
    def _clear_entries(entries, keys=None):
        for k, e in entries.items():
            if keys is None or k in keys:
                e.delete(0, "end")

    def _login(self, entries):
        """Check account number + PIN. Returns the account dict or None."""
        account_no = self._val(entries, "acc")
        pin = self._val(entries, "pin")
        if not account_no or not pin:
            self._status("Enter your account number and PIN.")
            return None
        if not pin.isdigit():
            self._status("PIN must be 4 digits.")
            return None
        user = self.bank.find_user(account_no, int(pin))
        if user is None:
            self._status("No account matches that account number and PIN.")
        return user

    LOGIN = [("acc", "Account number", False), ("pin", "4-digit PIN", True)]

    # ---------- create ----------
    def view_create(self):
        fields = [
            ("name", "Full name", False),
            ("age", "Age", False),
            ("contact", "Contact number", False),
            ("email", "Email address", False),
            ("pin", "Choose a 4-digit PIN", True),
        ]
        self._form("Create account", "You must be 18 or older. Your account number is generated for you.",
                   fields, "Create account", self.do_create)

    def do_create(self, e):
        name = self._val(e, "name")
        age = self._val(e, "age")
        contact = self._val(e, "contact")
        email = self._val(e, "email")
        pin = self._val(e, "pin")

        if not name:
            return self._status("Enter your name.")
        if not age.isdigit():
            return self._status("Age must be a number.")
        if int(age) < 18:
            return self._status("You must be at least 18 to open an account.")
        if not (contact.isdigit() and len(contact) == 10):
            return self._status("Contact number must be 10 digits.")
        if "@" not in email or "." not in email:
            return self._status("Enter a valid email address.")
        if not (pin.isdigit() and len(pin) == 4):
            return self._status("PIN must be exactly 4 digits.")

        info = {
            "name": name,
            "age": int(age),
            "contact": int(contact),
            "email": email,
            "pin": int(pin),
            "accountNo.": self.bank.generate_account_no(),
            "balance": 0,
        }
        self.bank.data.append(info)
        self.bank.save()
        self._render_details(info, banner="Account created. Save your account number: you need it to sign in.")

    # ---------- deposit ----------
    def view_deposit(self):
        self._form("Deposit money", f"You can deposit up to {MAX_DEPOSIT:,} at a time.",
                   self.LOGIN + [("amount", "Amount", False)],
                   "Deposit", self.do_deposit)

    def do_deposit(self, e):
        user = self._login(e)
        if not user:
            return
        amount = self._val(e, "amount")
        if not amount.isdigit() or int(amount) <= 0:
            return self._status("Enter an amount greater than 0.")
        amount = int(amount)
        if amount > MAX_DEPOSIT:
            return self._status(f"The most you can deposit at once is {MAX_DEPOSIT:,}.")
        user["balance"] += amount
        self.bank.save()
        self._clear_entries(e, ["amount"])
        self._status(f"Deposited {amount:,}. New balance: {user['balance']:,}.", ok=True)

    # ---------- withdraw ----------
    def view_withdraw(self):
        self._form("Withdraw money", "You can withdraw up to your current balance.",
                   self.LOGIN + [("amount", "Amount", False)],
                   "Withdraw", self.do_withdraw)

    def do_withdraw(self, e):
        user = self._login(e)
        if not user:
            return
        amount = self._val(e, "amount")
        if not amount.isdigit() or int(amount) <= 0:
            return self._status("Enter an amount greater than 0.")
        amount = int(amount)
        if amount > user["balance"]:
            return self._status(f"Insufficient funds. Your balance is {user['balance']:,}.")
        user["balance"] -= amount
        self.bank.save()
        self._clear_entries(e, ["amount"])
        self._status(f"Withdrew {amount:,}. New balance: {user['balance']:,}.", ok=True)

    # ---------- details ----------
    def view_details(self):
        self._form("View details", "Sign in to see your account information.",
                   self.LOGIN, "Show details", self.do_details)

    def do_details(self, e):
        user = self._login(e)
        if user:
            self._render_details(user)

    def _render_details(self, user, banner=None):
        self._clear()
        self._header("Account details", banner or "")
        card = tk.Frame(self.content, bg=CARD, padx=24, pady=20,
                        highlightbackground=LINE, highlightthickness=1)
        card.pack(anchor="w", fill="x")
        card.columnconfigure(1, weight=1)

        rows = [
            ("Account number", user["accountNo."], True),
            ("Name", user["name"], False),
            ("Age", user["age"], False),
            ("Contact", user["contact"], False),
            ("Email", user["email"], False),
            ("PIN", "••••", False),
            ("Balance", f"{user['balance']:,}", False),
        ]
        for i, (label, value, copyable) in enumerate(rows):
            tk.Label(card, text=label, bg=CARD, fg=MUTED, font=(FONT, 10),
                     width=18, anchor="w").grid(row=i, column=0, sticky="w", pady=7)
            if copyable:
                # read-only entry so the account number can be selected and copied
                var = tk.StringVar(value=str(value))
                ent = ttk.Entry(card, textvariable=var, state="readonly",
                                font=(FONT, 12, "bold"), width=22)
                ent.grid(row=i, column=1, sticky="w", pady=7)
            else:
                tk.Label(card, text=str(value), bg=CARD, fg=INK,
                         font=(FONT, 12, "bold" if label == "Balance" else "normal"),
                         anchor="w").grid(row=i, column=1, sticky="w", pady=7)

    # ---------- update ----------
    def view_update(self):
        fields = self.LOGIN + [
            ("name", "New name", False),
            ("age", "New age", False),
            ("contact", "New contact", False),
            ("email", "New email", False),
            ("new_pin", "New PIN", True),
        ]
        self._form("Update details",
                   "Leave a field empty to keep it as it is. Account number and balance can't be changed.",
                   fields, "Save changes", self.do_update)

    def do_update(self, e):
        user = self._login(e)
        if not user:
            return

        name = self._val(e, "name")
        age = self._val(e, "age")
        contact = self._val(e, "contact")
        email = self._val(e, "email")
        new_pin = self._val(e, "new_pin")

        if age and (not age.isdigit() or int(age) < 18):
            return self._status("Age must be a number, 18 or older.")
        if contact and not (contact.isdigit() and len(contact) == 10):
            return self._status("Contact number must be 10 digits.")
        if email and ("@" not in email or "." not in email):
            return self._status("Enter a valid email address.")
        if new_pin and not (new_pin.isdigit() and len(new_pin) == 4):
            return self._status("New PIN must be exactly 4 digits.")

        if not any([name, age, contact, email, new_pin]):
            return self._status("Nothing to update. Fill in at least one field.")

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

        self.bank.save()
        self._clear_entries(e, ["name", "age", "contact", "email", "new_pin"])
        if new_pin:
            self._clear_entries(e, ["pin"])
        self._status("Details updated.", ok=True)

    # ---------- delete ----------
    def view_delete(self):
        self._form("Delete account", "This permanently removes your account and its balance.",
                   self.LOGIN, "Delete account", self.do_delete, danger=True)

    def do_delete(self, e):
        user = self._login(e)
        if not user:
            return
        if not messagebox.askyesno(
            "Delete account",
            f"Delete account {user['accountNo.']} for {user['name']}?\nThis can't be undone.",
            icon="warning",
        ):
            return self._status("Cancelled. Your account was not deleted.", ok=True)
        self.bank.data.remove(user)
        self.bank.save()
        self._clear_entries(e)
        self._status("Account deleted.", ok=True)


if __name__ == "__main__":
    App().mainloop()