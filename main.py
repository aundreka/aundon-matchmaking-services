import csv
import json
import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from dataclasses import dataclass, field
from typing import List, Dict, Optional

DATA_FILE = "users_data.csv"

INTEREST_OPTIONS = [
    "games", "movies", "cooking", "music", "travel", "reading",
    "sports", "fitness", "technology", "art", "anime", "photography"
]


@dataclass
class User:
    email: str
    password: str
    name: str
    age: int
    bio: str = ""
    location: str = ""
    profession: str = ""
    interests: List[str] = field(default_factory=list)
    likes_sent: List[str] = field(default_factory=list)
    likes_received: List[str] = field(default_factory=list)
    matches: List[str] = field(default_factory=list)
    notifications: List[str] = field(default_factory=list)
    activity_log: List[str] = field(default_factory=list)
    messages: Dict[str, List[Dict[str, str]]] = field(default_factory=dict)

    def to_row(self) -> Dict[str, str]:
        return {
            "email": self.email,
            "password": self.password,
            "name": self.name,
            "age": str(self.age),
            "bio": self.bio,
            "location": self.location,
            "profession": self.profession,
            "interests": json.dumps(self.interests),
            "likes_sent": json.dumps(self.likes_sent),
            "likes_received": json.dumps(self.likes_received),
            "matches": json.dumps(self.matches),
            "notifications": json.dumps(self.notifications),
            "activity_log": json.dumps(self.activity_log),
            "messages": json.dumps(self.messages),
        }

    @staticmethod
    def from_row(row: Dict[str, str]) -> "User":
        def loads_list(key: str):
            try:
                return json.loads(row.get(key, "[]") or "[]")
            except json.JSONDecodeError:
                return []

        def loads_dict(key: str):
            try:
                return json.loads(row.get(key, "{}") or "{}")
            except json.JSONDecodeError:
                return {}

        return User(
            email=row.get("email", ""),
            password=row.get("password", ""),
            name=row.get("name", ""),
            age=int(row.get("age", 0) or 0),
            bio=row.get("bio", ""),
            location=row.get("location", ""),
            profession=row.get("profession", ""),
            interests=loads_list("interests"),
            likes_sent=loads_list("likes_sent"),
            likes_received=loads_list("likes_received"),
            matches=loads_list("matches"),
            notifications=loads_list("notifications"),
            activity_log=loads_list("activity_log"),
            messages=loads_dict("messages"),
        )

    def log(self, text: str) -> None:
        self.activity_log.append(text)

    def add_notification(self, text: str) -> None:
        self.notifications.append(text)


class UserManager:
    FIELDNAMES = [
        "email", "password", "name", "age", "bio", "location", "profession",
        "interests", "likes_sent", "likes_received", "matches",
        "notifications", "activity_log", "messages"
    ]

    def __init__(self, data_file: str = DATA_FILE):
        self.data_file = data_file
        self.users: Dict[str, User] = {}
        self.load_users_data()

    def load_users_data(self) -> None:
        self.users = {}
        if not os.path.exists(self.data_file):
            return

        with open(self.data_file, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                user = User.from_row(row)
                if user.email:
                    self.users[user.email] = user

    def save_users_data(self) -> None:
        with open(self.data_file, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=self.FIELDNAMES)
            writer.writeheader()
            for user in self.users.values():
                writer.writerow(user.to_row())

    def add_user(self, user: User) -> bool:
        if user.email in self.users:
            return False
        self.users[user.email] = user
        self.save_users_data()
        return True

    def authenticate(self, email: str, password: str) -> Optional[User]:
        user = self.users.get(email)
        if user and user.password == password:
            return user
        return None

    def get_user(self, email: str) -> Optional[User]:
        return self.users.get(email)

    def all_other_users(self, current_email: str) -> List[User]:
        return [u for email, u in self.users.items() if email != current_email]

    def send_message(self, sender: User, receiver_email: str, message: str) -> bool:
        receiver = self.get_user(receiver_email)
        if not receiver or not message.strip():
            return False

        sender.messages.setdefault(receiver_email, []).append({"from": sender.email, "text": message})
        receiver.messages.setdefault(sender.email, []).append({"from": sender.email, "text": message})

        sender.log(f"Sent a message to {receiver.name}.")
        receiver.log(f"Received a message from {sender.name}.")
        receiver.add_notification(f"New message from {sender.name}.")
        self.save_users_data()
        return True

    def like_user(self, liker: User, target_email: str) -> str:
        target = self.get_user(target_email)
        if not target:
            return "User not found."
        if target_email == liker.email:
            return "You cannot like yourself."
        if target_email in liker.likes_sent:
            return "You already liked this user."

        liker.likes_sent.append(target_email)
        target.likes_received.append(liker.email)
        liker.log(f"Liked {target.name}.")
        target.add_notification(f"{liker.name} liked your profile.")

        if liker.email in target.likes_sent:
            if target_email not in liker.matches:
                liker.matches.append(target_email)
            if liker.email not in target.matches:
                target.matches.append(liker.email)
            liker.add_notification(f"It is a match with {target.name}!")
            target.add_notification(f"It is a match with {liker.name}!")
            liker.log(f"Matched with {target.name}.")
            target.log(f"Matched with {liker.name}.")
            self.save_users_data()
            return f"You liked {target.name}. It's a match!"

        self.save_users_data()
        return f"You liked {target.name}."

    def search_users(
        self,
        current_email: str,
        name_keyword: str = "",
        location_keyword: str = "",
        profession_keyword: str = "",
        min_age: Optional[int] = None,
        max_age: Optional[int] = None,
        interest_keyword: str = "",
    ) -> List[User]:
        result = []
        for user in self.all_other_users(current_email):
            if name_keyword and name_keyword.lower() not in user.name.lower():
                continue
            if location_keyword and location_keyword.lower() not in user.location.lower():
                continue
            if profession_keyword and profession_keyword.lower() not in user.profession.lower():
                continue
            if min_age is not None and user.age < min_age:
                continue
            if max_age is not None and user.age > max_age:
                continue
            if interest_keyword:
                joined = ", ".join(user.interests).lower()
                if interest_keyword.lower() not in joined:
                    continue
            result.append(user)
        return result

    def suggested_matches(self, current_user: User) -> List[User]:
        scored = []
        for user in self.all_other_users(current_user.email):
            common = len(set(current_user.interests) & set(user.interests))
            if common > 0:
                scored.append((common, user))
        scored.sort(key=lambda item: (-item[0], item[1].name.lower()))
        return [user for _, user in scored]


class MatchmakingApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Aundon Matchmaking Services")
        self.geometry("1180x700")
        self.minsize(1100, 650)
        self.configure(bg="#f7d8e5")

        self.user_manager = UserManager()
        self.current_user: Optional[User] = None

        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure("TFrame", background="#fff7fb")
        self.style.configure("Card.TFrame", background="#ffffff")
        self.style.configure("TLabel", background="#fff7fb", font=("Segoe UI", 10))
        self.style.configure("Header.TLabel", background="#fff7fb", font=("Segoe UI", 20, "bold"), foreground="#b03060")
        self.style.configure("Sub.TLabel", background="#fff7fb", font=("Segoe UI", 11))
        self.style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))
        self.style.configure("Treeview", font=("Segoe UI", 10), rowheight=28)
        self.style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

        self.container = ttk.Frame(self, padding=16)
        self.container.pack(fill="both", expand=True)

        self.left_panel = ttk.Frame(self.container, style="Card.TFrame", padding=16)
        self.right_panel = ttk.Frame(self.container, style="Card.TFrame", padding=16)
        self.left_panel.pack(side="left", fill="y", padx=(0, 10))
        self.right_panel.pack(side="right", fill="both", expand=True)

        self.brand_label = ttk.Label(self.left_panel, text="Aundon Matchmaking", style="Header.TLabel")
        self.brand_label.pack(anchor="w", pady=(0, 8))
        self.status_label = ttk.Label(self.left_panel, text="Please log in or create an account.", style="Sub.TLabel", wraplength=220)
        self.status_label.pack(anchor="w", pady=(0, 16))

        self.nav_frame = ttk.Frame(self.left_panel)
        self.nav_frame.pack(fill="y", expand=True)

        self.content_title = ttk.Label(self.right_panel, text="Welcome", style="Header.TLabel")
        self.content_title.pack(anchor="w")
        self.content_subtitle = ttk.Label(
            self.right_panel,
            text="Create an account or sign in to start using the app.",
            style="Sub.TLabel"
        )
        self.content_subtitle.pack(anchor="w", pady=(0, 12))

        self.content_frame = ttk.Frame(self.right_panel)
        self.content_frame.pack(fill="both", expand=True)

        self.show_logged_out_menu()

    def clear_nav(self):
        for widget in self.nav_frame.winfo_children():
            widget.destroy()

    def clear_content(self):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

    def set_header(self, title: str, subtitle: str = ""):
        self.content_title.config(text=title)
        self.content_subtitle.config(text=subtitle)

    def nav_button(self, text: str, command):
        ttk.Button(self.nav_frame, text=text, command=command, style="Accent.TButton").pack(fill="x", pady=4)

    def show_logged_out_menu(self):
        self.current_user = None
        self.clear_nav()
        self.set_header("Welcome", "Create an account or log in to continue.")
        self.status_label.config(text="Please log in or create an account.")
        self.nav_button("Create Account", self.show_create_account)
        self.nav_button("Log In", self.show_login)
        self.nav_button("Exit", self.destroy)
        self.show_welcome_screen()

    def show_logged_in_menu(self):
        self.clear_nav()
        if not self.current_user:
            return
        self.status_label.config(text=f"Logged in as\n{self.current_user.name}\n{self.current_user.email}")
        self.nav_button("Profile", self.show_profile)
        self.nav_button("Messages", self.show_messages)
        self.nav_button("Notifications", self.show_notifications)
        self.nav_button("Find a Match", self.show_find_match)
        self.nav_button("See Who Likes You", self.show_likes_received)
        self.nav_button("See Your Matches", self.show_matches)
        self.nav_button("Manage Account", self.show_manage_account)
        self.nav_button("Activity Log", self.show_activity_log)
        self.nav_button("View Users", self.show_all_users)
        self.nav_button("Log Out", self.logout)
        self.show_dashboard()

    def show_welcome_screen(self):
        self.clear_content()
        card = ttk.Frame(self.content_frame, style="Card.TFrame", padding=20)
        card.pack(fill="both", expand=True)
        ttk.Label(card, text="Welcome to Aundon Matchmaking Service!", style="Header.TLabel").pack(anchor="w", pady=(0, 12))
        msg = (
            "This desktop system lets users create profiles, add interests, search other users, "
            "like profiles, match with other people, exchange messages, view notifications, "
            "and manage account details."
        )
        ttk.Label(card, text=msg, wraplength=700, style="Sub.TLabel", justify="left").pack(anchor="w")

    def show_dashboard(self):
        self.clear_content()
        self.set_header("Dashboard", "Quick overview of your profile and activity.")
        if not self.current_user:
            return

        user = self.current_user
        top = ttk.Frame(self.content_frame)
        top.pack(fill="x", pady=(0, 10))

        profile_card = ttk.Frame(top, style="Card.TFrame", padding=16)
        profile_card.pack(side="left", fill="both", expand=True, padx=(0, 5))
        activity_card = ttk.Frame(top, style="Card.TFrame", padding=16)
        activity_card.pack(side="left", fill="both", expand=True, padx=(5, 0))

        ttk.Label(profile_card, text=f"{user.name}, {user.age}", style="Header.TLabel").pack(anchor="w")
        ttk.Label(profile_card, text=f"Location: {user.location or 'Not set'}", style="Sub.TLabel").pack(anchor="w", pady=2)
        ttk.Label(profile_card, text=f"Profession: {user.profession or 'Not set'}", style="Sub.TLabel").pack(anchor="w", pady=2)
        ttk.Label(profile_card, text=f"Interests: {', '.join(user.interests) if user.interests else 'None'}", style="Sub.TLabel", wraplength=420).pack(anchor="w", pady=2)
        ttk.Label(profile_card, text=f"Bio: {user.bio or 'No bio yet.'}", style="Sub.TLabel", wraplength=420).pack(anchor="w", pady=2)

        ttk.Label(activity_card, text="Activity Summary", style="Header.TLabel").pack(anchor="w")
        ttk.Label(activity_card, text=f"Likes received: {len(user.likes_received)}", style="Sub.TLabel").pack(anchor="w", pady=2)
        ttk.Label(activity_card, text=f"Matches: {len(user.matches)}", style="Sub.TLabel").pack(anchor="w", pady=2)
        ttk.Label(activity_card, text=f"Notifications: {len(user.notifications)}", style="Sub.TLabel").pack(anchor="w", pady=2)
        total_messages = sum(len(v) for v in user.messages.values())
        ttk.Label(activity_card, text=f"Messages in inbox: {total_messages}", style="Sub.TLabel").pack(anchor="w", pady=2)

        quick = ttk.Frame(self.content_frame, style="Card.TFrame", padding=16)
        quick.pack(fill="both", expand=True)
        ttk.Label(quick, text="Quick Actions", style="Header.TLabel").pack(anchor="w", pady=(0, 10))

        btns = ttk.Frame(quick)
        btns.pack(anchor="w")
        ttk.Button(btns, text="Edit Profile", command=self.show_profile).grid(row=0, column=0, padx=5, pady=5, sticky="w")
        ttk.Button(btns, text="Find Matches", command=self.show_find_match).grid(row=0, column=1, padx=5, pady=5, sticky="w")
        ttk.Button(btns, text="Messages", command=self.show_messages).grid(row=1, column=0, padx=5, pady=5, sticky="w")
        ttk.Button(btns, text="Notifications", command=self.show_notifications).grid(row=1, column=1, padx=5, pady=5, sticky="w")

    def show_create_account(self):
        self.clear_content()
        self.set_header("Create Account", "Fill in the required fields to register.")

        form = ttk.Frame(self.content_frame, style="Card.TFrame", padding=20)
        form.pack(fill="both", expand=True)

        entries = {}
        fields = [
            ("Email", "email"),
            ("Password", "password"),
            ("Name", "name"),
            ("Age", "age"),
            ("Bio", "bio"),
            ("Location", "location"),
            ("Profession", "profession"),
        ]

        for i, (label_text, key) in enumerate(fields):
            ttk.Label(form, text=label_text).grid(row=i, column=0, sticky="w", padx=6, pady=6)
            if key == "bio":
                widget = tk.Text(form, width=50, height=4)
                widget.grid(row=i, column=1, sticky="ew", padx=6, pady=6)
            else:
                widget = ttk.Entry(form, width=52, show="*" if key == "password" else "")
                widget.grid(row=i, column=1, sticky="ew", padx=6, pady=6)
            entries[key] = widget

        ttk.Label(form, text="Interests").grid(row=len(fields), column=0, sticky="nw", padx=6, pady=6)
        interests_box = tk.Listbox(form, selectmode="multiple", height=8, exportselection=False)
        for item in INTEREST_OPTIONS:
            interests_box.insert("end", item)
        interests_box.grid(row=len(fields), column=1, sticky="ew", padx=6, pady=6)

        form.columnconfigure(1, weight=1)

        def submit():
            email = entries["email"].get().strip()
            password = entries["password"].get().strip()
            name = entries["name"].get().strip()
            age_text = entries["age"].get().strip()
            bio = entries["bio"].get("1.0", "end").strip()
            location = entries["location"].get().strip()
            profession = entries["profession"].get().strip()
            selected_interests = [interests_box.get(i) for i in interests_box.curselection()]

            if not email or not password or not name or not age_text:
                messagebox.showerror("Error", "Email, password, name, and age are required.")
                return

            try:
                age = int(age_text)
            except ValueError:
                messagebox.showerror("Error", "Age must be a valid number.")
                return

            if age < 18:
                messagebox.showerror("Age Restriction", "Registration is only allowed for users 18 and above.")
                return

            user = User(
                email=email,
                password=password,
                name=name,
                age=age,
                bio=bio,
                location=location,
                profession=profession,
                interests=selected_interests,
            )
            user.log("Account created.")

            if not self.user_manager.add_user(user):
                messagebox.showerror("Error", "An account with this email already exists.")
                return

            messagebox.showinfo("Success", "Your account has been created successfully. You can now log in.")
            self.show_login()

        ttk.Button(form, text="Create Account", command=submit).grid(row=len(fields) + 1, column=1, sticky="e", padx=6, pady=12)

    def show_login(self):
        self.clear_content()
        self.set_header("Log In", "Enter your email and password.")

        box = ttk.Frame(self.content_frame, style="Card.TFrame", padding=20)
        box.pack(pady=40)

        ttk.Label(box, text="Email").grid(row=0, column=0, sticky="w", padx=6, pady=6)
        email_entry = ttk.Entry(box, width=40)
        email_entry.grid(row=0, column=1, padx=6, pady=6)

        ttk.Label(box, text="Password").grid(row=1, column=0, sticky="w", padx=6, pady=6)
        password_entry = ttk.Entry(box, width=40, show="*")
        password_entry.grid(row=1, column=1, padx=6, pady=6)

        def submit():
            email = email_entry.get().strip()
            password = password_entry.get().strip()
            user = self.user_manager.authenticate(email, password)
            if not user:
                messagebox.showerror("Login Failed", "Invalid email or password.")
                return
            self.current_user = user
            self.show_logged_in_menu()

        ttk.Button(box, text="Log In", command=submit).grid(row=2, column=1, sticky="e", padx=6, pady=12)

    def refresh_current_user(self):
        if self.current_user:
            self.current_user = self.user_manager.get_user(self.current_user.email)

    def show_profile(self):
        self.refresh_current_user()
        self.clear_content()
        self.set_header("Profile", "View and update your profile details.")
        if not self.current_user:
            return
        user = self.current_user

        card = ttk.Frame(self.content_frame, style="Card.TFrame", padding=20)
        card.pack(fill="both", expand=True)

        info = [
            ("Name", user.name),
            ("Email", user.email),
            ("Age", str(user.age)),
            ("Location", user.location or "Not set"),
            ("Profession", user.profession or "Not set"),
            ("Bio", user.bio or "Not set"),
            ("Interests", ", ".join(user.interests) if user.interests else "None"),
        ]
        for i, (k, v) in enumerate(info):
            ttk.Label(card, text=f"{k}:", font=("Segoe UI", 10, "bold")).grid(row=i, column=0, sticky="nw", padx=6, pady=6)
            ttk.Label(card, text=v, wraplength=700, justify="left").grid(row=i, column=1, sticky="w", padx=6, pady=6)

        button_row = ttk.Frame(card)
        button_row.grid(row=len(info), column=1, sticky="w", pady=12)
        ttk.Button(button_row, text="Edit Profile", command=self.edit_profile_dialog).pack(side="left", padx=4)
        ttk.Button(button_row, text="Edit Interests", command=self.edit_interests_dialog).pack(side="left", padx=4)
        ttk.Button(button_row, text="View Activity Log", command=self.show_activity_log).pack(side="left", padx=4)

    def edit_profile_dialog(self):
        self.refresh_current_user()
        if not self.current_user:
            return
        user = self.current_user

        dialog = tk.Toplevel(self)
        dialog.title("Edit Profile")
        dialog.geometry("520x420")
        dialog.transient(self)
        dialog.grab_set()

        ttk.Label(dialog, text="Bio").grid(row=0, column=0, sticky="nw", padx=10, pady=10)
        bio_text = tk.Text(dialog, width=45, height=5)
        bio_text.grid(row=0, column=1, padx=10, pady=10)
        bio_text.insert("1.0", user.bio)

        ttk.Label(dialog, text="Location").grid(row=1, column=0, sticky="w", padx=10, pady=10)
        location_entry = ttk.Entry(dialog, width=45)
        location_entry.grid(row=1, column=1, padx=10, pady=10)
        location_entry.insert(0, user.location)

        ttk.Label(dialog, text="Profession").grid(row=2, column=0, sticky="w", padx=10, pady=10)
        profession_entry = ttk.Entry(dialog, width=45)
        profession_entry.grid(row=2, column=1, padx=10, pady=10)
        profession_entry.insert(0, user.profession)

        def save_changes():
            user.bio = bio_text.get("1.0", "end").strip()
            user.location = location_entry.get().strip()
            user.profession = profession_entry.get().strip()
            user.log("Updated profile information.")
            self.user_manager.save_users_data()
            dialog.destroy()
            messagebox.showinfo("Saved", "Your profile has been updated.")
            self.show_profile()

        ttk.Button(dialog, text="Save", command=save_changes).grid(row=3, column=1, sticky="e", padx=10, pady=14)

    def edit_interests_dialog(self):
        self.refresh_current_user()
        if not self.current_user:
            return
        user = self.current_user

        dialog = tk.Toplevel(self)
        dialog.title("Edit Interests")
        dialog.geometry("320x320")
        dialog.transient(self)
        dialog.grab_set()

        box = tk.Listbox(dialog, selectmode="multiple", height=12, exportselection=False)
        box.pack(fill="both", expand=True, padx=12, pady=12)
        for item in INTEREST_OPTIONS:
            box.insert("end", item)
            if item in user.interests:
                box.selection_set("end")

        def save_changes():
            user.interests = [box.get(i) for i in box.curselection()]
            user.log("Updated interests.")
            self.user_manager.save_users_data()
            dialog.destroy()
            messagebox.showinfo("Saved", "Your interests have been updated.")
            self.show_profile()

        ttk.Button(dialog, text="Save Interests", command=save_changes).pack(pady=(0, 12))

    def show_manage_account(self):
        self.refresh_current_user()
        self.clear_content()
        self.set_header("Manage Account", "Update your email and password.")
        if not self.current_user:
            return
        user = self.current_user

        card = ttk.Frame(self.content_frame, style="Card.TFrame", padding=20)
        card.pack(fill="x")

        ttk.Label(card, text="New Email").grid(row=0, column=0, sticky="w", padx=6, pady=6)
        email_entry = ttk.Entry(card, width=45)
        email_entry.grid(row=0, column=1, padx=6, pady=6)
        email_entry.insert(0, user.email)

        ttk.Label(card, text="New Password").grid(row=1, column=0, sticky="w", padx=6, pady=6)
        password_entry = ttk.Entry(card, width=45, show="*")
        password_entry.grid(row=1, column=1, padx=6, pady=6)
        password_entry.insert(0, user.password)

        def save_account():
            new_email = email_entry.get().strip()
            new_password = password_entry.get().strip()
            if not new_email or not new_password:
                messagebox.showerror("Error", "Email and password cannot be empty.")
                return

            if new_email != user.email and new_email in self.user_manager.users:
                messagebox.showerror("Error", "That email is already in use.")
                return

            old_email = user.email
            user.password = new_password
            user.email = new_email

            if new_email != old_email:
                self.user_manager.users[new_email] = user
                del self.user_manager.users[old_email]

                for other in self.user_manager.users.values():
                    other.likes_sent = [new_email if x == old_email else x for x in other.likes_sent]
                    other.likes_received = [new_email if x == old_email else x for x in other.likes_received]
                    other.matches = [new_email if x == old_email else x for x in other.matches]
                    if old_email in other.messages:
                        other.messages[new_email] = other.messages.pop(old_email)

            user.log("Updated account credentials.")
            self.user_manager.save_users_data()
            self.current_user = user
            messagebox.showinfo("Saved", "Account details updated successfully.")
            self.show_manage_account()
            self.show_logged_in_menu()

        ttk.Button(card, text="Save Changes", command=save_account).grid(row=2, column=1, sticky="e", padx=6, pady=12)

    def show_messages(self):
        self.refresh_current_user()
        self.clear_content()
        self.set_header("Messages", "View conversations and send messages.")
        if not self.current_user:
            return
        user = self.current_user

        wrapper = ttk.Frame(self.content_frame)
        wrapper.pack(fill="both", expand=True)

        left = ttk.Frame(wrapper, style="Card.TFrame", padding=16)
        left.pack(side="left", fill="y", padx=(0, 8))
        right = ttk.Frame(wrapper, style="Card.TFrame", padding=16)
        right.pack(side="left", fill="both", expand=True)

        ttk.Label(left, text="Conversations", style="Header.TLabel").pack(anchor="w", pady=(0, 8))
        convo_list = tk.Listbox(left, width=30, exportselection=False)
        convo_list.pack(fill="y", expand=True)

        contacts = list(user.messages.keys())
        for email in contacts:
            other = self.user_manager.get_user(email)
            display = other.name if other else email
            convo_list.insert("end", f"{display} ({email})")

        chat_text = tk.Text(right, state="disabled", wrap="word")
        chat_text.pack(fill="both", expand=True, pady=(0, 10))

        compose = ttk.Frame(right)
        compose.pack(fill="x")
        target_var = tk.StringVar()
        ttk.Label(compose, text="Send to (email):").grid(row=0, column=0, padx=4, pady=4, sticky="w")
        ttk.Entry(compose, textvariable=target_var, width=35).grid(row=0, column=1, padx=4, pady=4, sticky="ew")
        message_var = tk.StringVar()
        ttk.Entry(compose, textvariable=message_var).grid(row=1, column=0, columnspan=2, padx=4, pady=4, sticky="ew")
        compose.columnconfigure(1, weight=1)

        def load_conversation(_event=None):
            sel = convo_list.curselection()
            if not sel:
                return
            email = contacts[sel[0]]
            target_var.set(email)
            messages = user.messages.get(email, [])
            chat_text.config(state="normal")
            chat_text.delete("1.0", "end")
            for msg in messages:
                sender = "You" if msg["from"] == user.email else (self.user_manager.get_user(msg["from"]).name if self.user_manager.get_user(msg["from"]) else msg["from"])
                chat_text.insert("end", f"{sender}: {msg['text']}\n")
            chat_text.config(state="disabled")

        convo_list.bind("<<ListboxSelect>>", load_conversation)

        def send_message_action():
            target = target_var.get().strip()
            text = message_var.get().strip()
            if not target or not text:
                messagebox.showerror("Error", "Please enter a recipient email and a message.")
                return
            if target not in self.user_manager.users:
                messagebox.showerror("Error", "Recipient does not exist.")
                return
            if self.user_manager.send_message(user, target, text):
                message_var.set("")
                self.refresh_current_user()
                self.show_messages()
            else:
                messagebox.showerror("Error", "Unable to send the message.")

        ttk.Button(compose, text="Send Message", command=send_message_action).grid(row=2, column=1, sticky="e", padx=4, pady=6)

    def show_notifications(self):
        self.refresh_current_user()
        self.clear_content()
        self.set_header("Notifications", "Recent likes, matches, and message alerts.")
        if not self.current_user:
            return
        user = self.current_user

        card = ttk.Frame(self.content_frame, style="Card.TFrame", padding=16)
        card.pack(fill="both", expand=True)

        listbox = tk.Listbox(card)
        listbox.pack(fill="both", expand=True)
        for note in user.notifications:
            listbox.insert("end", note)
        if not user.notifications:
            listbox.insert("end", "No notifications yet.")

        def clear_notifications():
            user.notifications.clear()
            self.user_manager.save_users_data()
            self.show_notifications()

        ttk.Button(card, text="Clear Notifications", command=clear_notifications).pack(anchor="e", pady=(10, 0))

    def show_find_match(self):
        self.refresh_current_user()
        self.clear_content()
        self.set_header("Find a Match", "Suggested matches and advanced search.")
        if not self.current_user:
            return

        notebook = ttk.Notebook(self.content_frame)
        notebook.pack(fill="both", expand=True)

        suggested_tab = ttk.Frame(notebook)
        search_tab = ttk.Frame(notebook)
        notebook.add(suggested_tab, text="Suggested Matches")
        notebook.add(search_tab, text="Advanced Search")

        self.build_suggested_matches_tab(suggested_tab)
        self.build_advanced_search_tab(search_tab)

    def build_suggested_matches_tab(self, parent):
        user = self.current_user
        if not user:
            return
        card = ttk.Frame(parent, style="Card.TFrame", padding=16)
        card.pack(fill="both", expand=True, padx=8, pady=8)

        columns = ("name", "age", "location", "profession", "common_interests")
        tree = ttk.Treeview(card, columns=columns, show="headings", height=14)
        for col, label, width in [
            ("name", "Name", 180),
            ("age", "Age", 80),
            ("location", "Location", 180),
            ("profession", "Profession", 180),
            ("common_interests", "Common Interests", 240),
        ]:
            tree.heading(col, text=label)
            tree.column(col, width=width)
        tree.pack(fill="both", expand=True)

        suggestions = self.user_manager.suggested_matches(user)
        for candidate in suggestions:
            common = sorted(set(user.interests) & set(candidate.interests))
            tree.insert("", "end", iid=candidate.email, values=(
                candidate.name, candidate.age, candidate.location, candidate.profession,
                ", ".join(common)
            ))

        def like_selected():
            selection = tree.selection()
            if not selection:
                messagebox.showerror("Error", "Select a user first.")
                return
            email = selection[0]
            result = self.user_manager.like_user(user, email)
            self.refresh_current_user()
            messagebox.showinfo("Result", result)
            self.show_find_match()

        def view_selected():
            selection = tree.selection()
            if not selection:
                messagebox.showerror("Error", "Select a user first.")
                return
            self.show_user_profile_popup(selection[0])

        btns = ttk.Frame(card)
        btns.pack(anchor="e", pady=(10, 0))
        ttk.Button(btns, text="View Profile", command=view_selected).pack(side="left", padx=4)
        ttk.Button(btns, text="Like User", command=like_selected).pack(side="left", padx=4)

    def build_advanced_search_tab(self, parent):
        user = self.current_user
        if not user:
            return

        wrapper = ttk.Frame(parent, style="Card.TFrame", padding=16)
        wrapper.pack(fill="both", expand=True, padx=8, pady=8)

        filters = ttk.Frame(wrapper)
        filters.pack(fill="x")

        name_var = tk.StringVar()
        location_var = tk.StringVar()
        profession_var = tk.StringVar()
        interest_var = tk.StringVar()
        min_age_var = tk.StringVar()
        max_age_var = tk.StringVar()

        items = [
            ("Name", name_var),
            ("Location", location_var),
            ("Profession", profession_var),
            ("Interest", interest_var),
            ("Min Age", min_age_var),
            ("Max Age", max_age_var),
        ]
        for i, (label, var) in enumerate(items):
            ttk.Label(filters, text=label).grid(row=i // 2, column=(i % 2) * 2, padx=6, pady=6, sticky="w")
            ttk.Entry(filters, textvariable=var, width=25).grid(row=i // 2, column=(i % 2) * 2 + 1, padx=6, pady=6, sticky="w")

        columns = ("name", "age", "location", "profession", "interests")
        tree = ttk.Treeview(wrapper, columns=columns, show="headings", height=12)
        for col, label, width in [
            ("name", "Name", 160),
            ("age", "Age", 60),
            ("location", "Location", 150),
            ("profession", "Profession", 150),
            ("interests", "Interests", 280),
        ]:
            tree.heading(col, text=label)
            tree.column(col, width=width)
        tree.pack(fill="both", expand=True, pady=(12, 0))

        def run_search():
            for row in tree.get_children():
                tree.delete(row)

            def parse_optional_int(value: str) -> Optional[int]:
                value = value.strip()
                return int(value) if value else None

            try:
                results = self.user_manager.search_users(
                    current_email=user.email,
                    name_keyword=name_var.get().strip(),
                    location_keyword=location_var.get().strip(),
                    profession_keyword=profession_var.get().strip(),
                    min_age=parse_optional_int(min_age_var.get()),
                    max_age=parse_optional_int(max_age_var.get()),
                    interest_keyword=interest_var.get().strip(),
                )
            except ValueError:
                messagebox.showerror("Error", "Age filters must be valid whole numbers.")
                return

            for candidate in results:
                tree.insert("", "end", iid=candidate.email, values=(
                    candidate.name, candidate.age, candidate.location,
                    candidate.profession, ", ".join(candidate.interests)
                ))
            if not results:
                messagebox.showinfo("Search", "No users matched your search criteria.")

        def like_selected():
            selection = tree.selection()
            if not selection:
                messagebox.showerror("Error", "Select a user first.")
                return
            email = selection[0]
            result = self.user_manager.like_user(user, email)
            self.refresh_current_user()
            messagebox.showinfo("Result", result)
            self.show_find_match()

        def view_selected():
            selection = tree.selection()
            if not selection:
                messagebox.showerror("Error", "Select a user first.")
                return
            self.show_user_profile_popup(selection[0])

        btns = ttk.Frame(wrapper)
        btns.pack(anchor="e", pady=(10, 0))
        ttk.Button(btns, text="Search", command=run_search).pack(side="left", padx=4)
        ttk.Button(btns, text="View Profile", command=view_selected).pack(side="left", padx=4)
        ttk.Button(btns, text="Like User", command=like_selected).pack(side="left", padx=4)

    def show_user_profile_popup(self, email: str):
        user = self.user_manager.get_user(email)
        if not user:
            messagebox.showerror("Error", "User not found.")
            return

        dialog = tk.Toplevel(self)
        dialog.title(user.name)
        dialog.geometry("450x320")
        dialog.transient(self)

        card = ttk.Frame(dialog, padding=18)
        card.pack(fill="both", expand=True)
        details = [
            ("Name", user.name),
            ("Age", user.age),
            ("Location", user.location or "Not set"),
            ("Profession", user.profession or "Not set"),
            ("Bio", user.bio or "No bio"),
            ("Interests", ", ".join(user.interests) if user.interests else "None"),
        ]
        for i, (k, v) in enumerate(details):
            ttk.Label(card, text=f"{k}:", font=("Segoe UI", 10, "bold")).grid(row=i, column=0, sticky="nw", padx=4, pady=6)
            ttk.Label(card, text=str(v), wraplength=280, justify="left").grid(row=i, column=1, sticky="w", padx=4, pady=6)

    def show_likes_received(self):
        self.refresh_current_user()
        self.clear_content()
        self.set_header("People Who Liked You", "View users who liked your profile.")
        if not self.current_user:
            return
        user = self.current_user

        card = ttk.Frame(self.content_frame, style="Card.TFrame", padding=16)
        card.pack(fill="both", expand=True)

        listbox = tk.Listbox(card)
        listbox.pack(fill="both", expand=True)

        emails = user.likes_received[:]
        for email in emails:
            other = self.user_manager.get_user(email)
            if other:
                listbox.insert("end", f"{other.name} - {other.location}")

        if not emails:
            listbox.insert("end", "No one has liked your profile yet.")

        def view_profile():
            sel = listbox.curselection()
            if not sel or not emails:
                return
            self.show_user_profile_popup(emails[sel[0]])

        ttk.Button(card, text="View Selected Profile", command=view_profile).pack(anchor="e", pady=(8, 0))

    def show_matches(self):
        self.refresh_current_user()
        self.clear_content()
        self.set_header("Your Matches", "People you matched with.")
        if not self.current_user:
            return
        user = self.current_user

        card = ttk.Frame(self.content_frame, style="Card.TFrame", padding=16)
        card.pack(fill="both", expand=True)

        columns = ("name", "location", "profession")
        tree = ttk.Treeview(card, columns=columns, show="headings", height=14)
        for col, label, width in [
            ("name", "Name", 220),
            ("location", "Location", 220),
            ("profession", "Profession", 220),
        ]:
            tree.heading(col, text=label)
            tree.column(col, width=width)
        tree.pack(fill="both", expand=True)

        for email in user.matches:
            other = self.user_manager.get_user(email)
            if other:
                tree.insert("", "end", iid=email, values=(other.name, other.location, other.profession))

        def message_selected():
            selection = tree.selection()
            if not selection:
                messagebox.showerror("Error", "Select a match first.")
                return
            target = selection[0]
            text = simpledialog.askstring("Send Message", "Enter your message:", parent=self)
            if text:
                self.user_manager.send_message(user, target, text)
                messagebox.showinfo("Sent", "Message sent successfully.")
                self.show_matches()

        def view_selected():
            selection = tree.selection()
            if not selection:
                messagebox.showerror("Error", "Select a match first.")
                return
            self.show_user_profile_popup(selection[0])

        btns = ttk.Frame(card)
        btns.pack(anchor="e", pady=(10, 0))
        ttk.Button(btns, text="View Profile", command=view_selected).pack(side="left", padx=4)
        ttk.Button(btns, text="Send Message", command=message_selected).pack(side="left", padx=4)

    def show_activity_log(self):
        self.refresh_current_user()
        self.clear_content()
        self.set_header("Activity Log", "Recent actions made in your account.")
        if not self.current_user:
            return
        user = self.current_user

        card = ttk.Frame(self.content_frame, style="Card.TFrame", padding=16)
        card.pack(fill="both", expand=True)

        listbox = tk.Listbox(card)
        listbox.pack(fill="both", expand=True)
        for item in user.activity_log:
            listbox.insert("end", item)
        if not user.activity_log:
            listbox.insert("end", "No activity recorded yet.")

    def show_all_users(self):
        self.refresh_current_user()
        self.clear_content()
        self.set_header("Registered Users", "Browse other available users.")
        if not self.current_user:
            return

        card = ttk.Frame(self.content_frame, style="Card.TFrame", padding=16)
        card.pack(fill="both", expand=True)

        columns = ("name", "age", "location", "profession", "interests")
        tree = ttk.Treeview(card, columns=columns, show="headings", height=15)
        for col, label, width in [
            ("name", "Name", 140),
            ("age", "Age", 60),
            ("location", "Location", 160),
            ("profession", "Profession", 160),
            ("interests", "Interests", 280),
        ]:
            tree.heading(col, text=label)
            tree.column(col, width=width)
        tree.pack(fill="both", expand=True)

        users = self.user_manager.all_other_users(self.current_user.email)
        for candidate in users:
            tree.insert("", "end", iid=candidate.email, values=(
                candidate.name, candidate.age, candidate.location,
                candidate.profession, ", ".join(candidate.interests)
            ))

        def view_selected():
            selection = tree.selection()
            if not selection:
                messagebox.showerror("Error", "Select a user first.")
                return
            self.show_user_profile_popup(selection[0])

        def like_selected():
            selection = tree.selection()
            if not selection:
                messagebox.showerror("Error", "Select a user first.")
                return
            result = self.user_manager.like_user(self.current_user, selection[0])
            self.refresh_current_user()
            messagebox.showinfo("Result", result)
            self.show_all_users()

        btns = ttk.Frame(card)
        btns.pack(anchor="e", pady=(10, 0))
        ttk.Button(btns, text="View Profile", command=view_selected).pack(side="left", padx=4)
        ttk.Button(btns, text="Like User", command=like_selected).pack(side="left", padx=4)

    def logout(self):
        if messagebox.askyesno("Log Out", "Are you sure you want to log out?"):
            self.show_logged_out_menu()


if __name__ == "__main__":
    app = MatchmakingApp()
    app.mainloop()
