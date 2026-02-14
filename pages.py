"""
UI Pages for the Onrota application.
Each page class handles rendering and user interaction for a specific view.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, cast
from datetime import date, timedelta
import calendar
import os

import tkinter as tk
from tkinter import ttk, filedialog

from uuid import uuid4

from models import Model, User, Manager, Admin, Team, Shift
from utils import (
    PADDING, PADDING_SMALL, PADDING_MEDIUM, PADDING_LARGE, PADDING_SECTION,
    hash_password, verify_password, sanitize_input,
    validate_registration_form, validate_login_form, validate_user_row, validate_new_user,
    validate_team_row, validate_new_team, validate_shift_row, validate_new_shift,
    check_duplicate_values, validate_cascade_delete_users, validate_directory_path,
    ROLE_USER, ROLE_MANAGER, ROLE_ADMIN,
    DATE_FORMAT_HINT, ENTRY_WIDTH_STANDARD, ENTRY_WIDTH_USERNAME, ENTRY_WIDTH_NAME,
    ENTRY_WIDTH_DATE, COMBOBOX_WIDTH_SHORT, COMBOBOX_WIDTH_MEDIUM, COMBOBOX_WIDTH_LONG,
    STATE_NORMAL, STATE_DISABLED, STATE_READONLY,
    USERNAME_MIN_LENGTH, USERNAME_MAX_LENGTH, PASSWORD_MIN_LENGTH,
    TEAM_NAME_MIN_LENGTH, TEAM_NAME_MAX_LENGTH,
    CALENDAR_CELL_WIDTH, CALENDAR_CELL_HEIGHT, CALENDAR_DAY_HEADER_WIDTH,
    BUTTON_WIDTH_STANDARD, BUTTON_WIDTH_WIDE
)

if TYPE_CHECKING:
    from app import App


class Page(ABC):
    """
    Abstract base class for all application pages.
    
    Attributes:
        title: Page title displayed in navigation
        disable_history: If True, page won't be added to navigation history
        disable_nav: If True, navigation buttons will be disabled
    """
    title: str = ""
    disable_history: bool = False
    disable_nav: bool = False

    def __init__(self, app: App) -> None:
        """
        Initialize page with reference to main application.
        
        Args:
            app: Main application instance
        """
        self.app = app

    @abstractmethod
    def render(self) -> None:
        """Render the page UI. Must be implemented by subclasses."""
        ...


class RotaSelectPage(Page):
    """Initial page for selecting the rota data directory."""
    
    title = "Rota Select"
    disable_history = True
    disable_nav = True

    def render(self) -> None:
        """Render directory selection interface."""
        default_dirname = os.getcwd() + "/test_data"
        dirname = tk.StringVar(value=default_dirname if os.path.isdir(default_dirname) else None)

        def browse() -> None:
            """Open directory browser dialog."""
            selected = filedialog.askdirectory(
                title="Select a rota dirname",
                initialdir=os.getcwd()
            )
            dirname.set(selected)
            update_button(selected)

        def open_folder() -> None:
            """Load data from selected directory and navigate to appropriate page."""
            Model.load_all(dirname.get())

            if not Admin.get_all():
                self.app.navigate(RegisterPage(self.app, role=Admin))()
            else:
                self.app.navigate(HomePage(self.app))()

        def on_key_release(_event: tk.Event) -> None:
            """Update button state when user types in entry field."""
            update_button(dirname.get())

        def update_button(name: str) -> None:
            """Enable/disable open button based on directory validity."""
            if name and os.path.isdir(name):
                open_button["state"] = "normal"
            else:
                open_button["state"] = "disabled"


        # Create form container with better spacing
        form_frame = ttk.LabelFrame(self.app.frame, text="Select Rota Directory", padding=(15, 15, 15, 15))
        form_frame.grid(row=0, column=0, **PADDING_SECTION, sticky="ew")
        form_frame.grid_columnconfigure(1, weight=1)

        ttk.Label(form_frame, text="Directory:").grid(column=0, row=0, sticky="e", **PADDING)
        entry = ttk.Entry(form_frame, textvariable=dirname, width=ENTRY_WIDTH_STANDARD)
        entry.grid(column=1, row=0, sticky="ew", **PADDING)
        entry.bind("<KeyRelease>", on_key_release)
        ttk.Button(form_frame, text="Browse", command=browse, width=BUTTON_WIDTH_STANDARD).grid(
            column=2, row=0, **PADDING
        )
        
        # Button container
        button_frame = tk.Frame(self.app.frame)
        button_frame.grid(row=1, column=0, **PADDING_MEDIUM)
        
        open_button = ttk.Button(
            button_frame, text="Open", command=open_folder, state=STATE_DISABLED, width=BUTTON_WIDTH_WIDE
        )
        open_button.pack()

        update_button(dirname.get())


class HomePage(Page):
    """Main calendar view showing shifts for the selected month."""
    
    title = "Home"

    def __init__(self, app: App, year: int | None = None, month: int | None = None) -> None:
        """
        Initialize home page with optional year/month.
        
        Args:
            app: Main application instance
            year: Year to display (defaults to current year)
            month: Month to display (defaults to current month)
        """
        super().__init__(app)
        today = date.today()
        self.year = year or today.year
        self.month = month or today.month

    def render(self) -> None:
        """Render calendar view with shifts."""
        # Configure frame to expand
        self.app.frame.grid_rowconfigure(1, weight=1)
        self.app.frame.grid_columnconfigure(0, weight=1)
        
        # Month navigation header with better styling
        header = ttk.LabelFrame(self.app.frame, text="Calendar Navigation", padding=(10, 10, 10, 10))
        header.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 0))
        header.grid_columnconfigure(1, weight=1)

        ttk.Button(header, text="◀", command=lambda: self._change_month(-1), width=5).grid(row=0, column=0, padx=5)
        ttk.Label(header, text=f"{calendar.month_name[self.month]} {self.year}",
                 font=("", 12, "bold"), anchor="center").grid(row=0, column=1, sticky="ew", padx=10)
        ttk.Button(header, text="▶", command=lambda: self._change_month(1), width=5).grid(row=0, column=2, padx=5)

        # Calendar container with scrollbars - fills remaining space
        cal_container = tk.Frame(self.app.frame)
        cal_container.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)
        cal_container.grid_rowconfigure(0, weight=1)
        cal_container.grid_columnconfigure(0, weight=1)
        
        # Canvas for scrolling (both vertical and horizontal)
        canvas = tk.Canvas(cal_container, highlightthickness=0)
        v_scrollbar = ttk.Scrollbar(cal_container, orient="vertical", command=canvas.yview)
        h_scrollbar = ttk.Scrollbar(cal_container, orient="horizontal", command=canvas.xview)
        
        cal_frame = tk.Frame(canvas)
        cal_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=cal_frame, anchor="nw")
        canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        canvas.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")

        # Day headers with better styling
        header_frame = tk.Frame(cal_frame, relief="raised", borderwidth=1)
        header_frame.grid(row=0, column=0, columnspan=7, sticky="ew")
        
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        for col, day in enumerate(days):
            label = ttk.Label(header_frame, text=day, width=CALENDAR_DAY_HEADER_WIDTH,
                            anchor="center", font=("", 10, "bold"))
            label.grid(row=0, column=col, **PADDING_SMALL)

        # Get data for display
        shifts = cast(list[Shift], Shift.get_all())
        users = cast(list[User], User.get_all_siblings())
        user_map = {u.id: u.username for u in users}

        # Configure grid weights for responsive layout
        for col in range(7):
            cal_frame.grid_columnconfigure(col, weight=1, minsize=CALENDAR_CELL_WIDTH)

        # Render calendar cells
        cal = calendar.Calendar(firstweekday=0)
        for row, week in enumerate(cal.monthdatescalendar(self.year, self.month), start=1):
            cal_frame.grid_rowconfigure(row, weight=1, minsize=CALENDAR_CELL_HEIGHT)
            for col, day in enumerate(week):
                cell = tk.Frame(cal_frame, relief="groove", borderwidth=1, bg="black")
                cell.grid(row=row, column=col, sticky="nsew", padx=1, pady=1)
                
                # Inner frame for content with padding
                inner = tk.Frame(cell, bg="black")
                inner.pack(fill="both", expand=True, padx=3, pady=3)

                # Day number with better styling
                if day.month == self.month:
                    day_label = tk.Label(inner, text=str(day.day), font=("", 10, "bold"),
                                       bg="black", anchor="nw")
                else:
                    day_label = tk.Label(inner, text=str(day.day), font=("", 9),
                                       fg="grey", bg="black", anchor="nw")
                day_label.pack(anchor="nw")

                # Show users on shift for this day
                day_str = day.isoformat()
                on_call = [
                    s for s in shifts
                    if s.start <= day_str <= s.end
                ]
                
                # Create scrollable frame for shifts if many
                if on_call:
                    shift_frame = tk.Frame(inner, bg="black")
                    shift_frame.pack(fill="both", expand=True, pady=(3, 0))
                    
                    for s in on_call:
                        name = user_map.get(s.user_id, "?")
                        shift_label = tk.Label(shift_frame, text=f"• {name}",
                                             fg="#0066cc", bg="black", anchor="w", font=("", 9))
                        shift_label.pack(anchor="w")

    def _change_month(self, delta: int) -> None:
        """
        Navigate to previous or next month.
        
        Args:
            delta: Number of months to move (-1 for previous, 1 for next)
        """
        m = self.month + delta
        y = self.year
        if m < 1:
            m = 12
            y -= 1
        elif m > 12:
            m = 1
            y += 1
        self.app.navigate(HomePage(self.app, year=y, month=m))()


class RegisterPage(Page):
    """User registration page."""
    
    title = "Register"

    def __init__(self, app: App, role: type[User] = User) -> None:
        """
        Initialize registration page for specific user role.
        
        Args:
            app: Main application instance
            role: User class to register (User, Manager, or Admin)
        """
        super().__init__(app)
        self.role = role
        self.disable_history = isinstance(role, type) and issubclass(role, Admin)
        self.disable_nav = isinstance(role, type) and issubclass(role, Admin)

    def render(self) -> None:
        """Render registration form."""
        username = tk.StringVar()
        password = tk.StringVar()
        confirm = tk.StringVar()

        # Error message container with fixed height
        error_container = tk.Frame(self.app.frame, height=60)
        error_container.grid(row=0, column=0, sticky="ew", **PADDING_MEDIUM)
        error_container.grid_propagate(False)
        
        errors_var = tk.StringVar()
        errors_label = ttk.Label(error_container, textvariable=errors_var, foreground="red", wraplength=400)
        errors_label.pack(expand=True)

        # Form container
        form_frame = ttk.LabelFrame(self.app.frame, text="Registration", padding=(15, 15, 15, 15))
        form_frame.grid(row=1, column=0, **PADDING_SECTION, sticky="ew")
        form_frame.grid_columnconfigure(1, weight=1)

        ttk.Label(form_frame, text="Username:", anchor="e").grid(column=0, row=0, sticky="e", **PADDING)
        ttk.Entry(form_frame, textvariable=username, width=ENTRY_WIDTH_USERNAME).grid(column=1, row=0, sticky="w", **PADDING)

        ttk.Label(form_frame, text="Password:", anchor="e").grid(column=0, row=1, sticky="e", **PADDING)
        ttk.Entry(form_frame, textvariable=password, show="*", width=ENTRY_WIDTH_USERNAME).grid(column=1, row=1, sticky="w", **PADDING)

        ttk.Label(form_frame, text="Confirm Password:", anchor="e").grid(column=0, row=2, sticky="e", **PADDING)
        ttk.Entry(form_frame, textvariable=confirm, show="*", width=ENTRY_WIDTH_USERNAME).grid(column=1, row=2, sticky="w", **PADDING)

        def validate(_event: tk.Event | None = None) -> bool:
            """Validate registration form inputs using pure function."""
            existing_usernames = [u.username for u in cast(list[User], User.get_all_siblings())]
            errors = validate_registration_form(
                username.get(),
                password.get(),
                confirm.get(),
                existing_usernames
            )
            
            errors_var.set("\n".join(errors))
            register_button["state"] = STATE_DISABLED if errors else STATE_NORMAL
            return not errors

        def register() -> None:
            """Process registration and create new user."""
            if not validate():
                return
            
            # Sanitize username and hash password
            clean_username = sanitize_input(username.get())
            hashed_password = hash_password(password.get())
            
            user = self.role(
                id=str(uuid4()),
                username=clean_username,
                password=hashed_password,
                team_id=""
            )
            self.role.add(user).save()
            self.app.user = user
            self.app.navigate(HomePage(self.app))()

        # Button container
        button_frame = tk.Frame(self.app.frame)
        button_frame.grid(row=2, column=0, **PADDING_MEDIUM)
        
        register_button = ttk.Button(
            button_frame, text="Register", command=register, state=STATE_DISABLED, width=BUTTON_WIDTH_WIDE
        )
        register_button.pack()

        # Bind validation to entry fields in form_frame
        for child in form_frame.winfo_children():
            if isinstance(child, ttk.Entry):
                child.bind("<KeyRelease>", validate)


class LoginPage(Page):
    """User login page."""
    
    title = "Log In"

    def render(self) -> None:
        """Render login form."""
        username = tk.StringVar()
        password = tk.StringVar()

        # Error message container with fixed height
        error_container = tk.Frame(self.app.frame, height=60)
        error_container.grid(row=0, column=0, sticky="ew", **PADDING_MEDIUM)
        error_container.grid_propagate(False)
        
        errors_var = tk.StringVar()
        errors_label = ttk.Label(error_container, textvariable=errors_var, foreground="red", wraplength=400)
        errors_label.pack(expand=True)

        # Form container
        form_frame = ttk.LabelFrame(self.app.frame, text="Login", padding=(15, 15, 15, 15))
        form_frame.grid(row=1, column=0, **PADDING_SECTION, sticky="ew")
        form_frame.grid_columnconfigure(1, weight=1)

        ttk.Label(form_frame, text="Username:", anchor="e").grid(column=0, row=0, sticky="e", **PADDING)
        ttk.Entry(form_frame, textvariable=username, width=ENTRY_WIDTH_USERNAME).grid(column=1, row=0, sticky="w", **PADDING)

        ttk.Label(form_frame, text="Password:", anchor="e").grid(column=0, row=1, sticky="e", **PADDING)
        ttk.Entry(form_frame, textvariable=password, show="*", width=ENTRY_WIDTH_USERNAME).grid(column=1, row=1, sticky="w", **PADDING)

        def validate(_event: tk.Event | None = None) -> bool:
            """Validate login form inputs using pure function."""
            errors = validate_login_form(username.get(), password.get())
            
            errors_var.set("\n".join(errors))
            login_button["state"] = STATE_DISABLED if errors else STATE_NORMAL
            return not errors

        def login() -> None:
            """Process login and authenticate user."""
            if not validate():
                return

            clean_username = sanitize_input(username.get())
            user = next(
                (u for u in cast(list[User], User.get_all_siblings())
                 if u.username == clean_username),
                None,
            )

            if user is None or not verify_password(password.get(), user.password):
                errors_var.set("Invalid username or password")
                login_button["state"] = STATE_DISABLED
                return

            self.app.user = user
            self.app.navigate(HomePage(self.app))()

        # Button container
        button_frame = tk.Frame(self.app.frame)
        button_frame.grid(row=2, column=0, **PADDING_MEDIUM)
        
        login_button = ttk.Button(
            button_frame, text="Log In", command=login, state=STATE_DISABLED, width=BUTTON_WIDTH_WIDE
        )
        login_button.pack()

        # Bind validation to entry fields in form_frame
        for child in form_frame.winfo_children():
            if isinstance(child, ttk.Entry):
                child.bind("<KeyRelease>", validate)


class AdminPage(Page):
    """Admin page for managing all users."""
    
    title = "Admin"

    def render(self) -> None:
        """Render user management interface."""
        users = cast(list[User], User.get_all_siblings())
        teams = cast(list[Team], Team.get_all())
        team_names = {t.id: t.name for t in teams}

        # Table container with scrollbar
        table_container = tk.Frame(self.app.frame)
        table_container.grid(row=0, column=0, sticky="nsew", **PADDING_MEDIUM)
        table_container.grid_rowconfigure(0, weight=1)
        table_container.grid_columnconfigure(0, weight=1)
        
        canvas = tk.Canvas(table_container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=canvas.yview)
        
        table = tk.Frame(canvas)
        table.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        
        canvas.create_window((0, 0), window=table, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Table headers
        header_frame = tk.Frame(table, relief="raised", borderwidth=1)
        header_frame.grid(row=0, column=0, columnspan=5, sticky="ew", pady=(0, 5))
        
        headers = ["Username", "Password", "Role", "Team", "Delete"]
        for col, h in enumerate(headers):
            ttk.Label(header_frame, text=h, font=("", 10, "bold")).grid(row=0, column=col, **PADDING)

        self.rows: list[dict[str, Any]] = []

        # Existing users
        for i, user in enumerate(users, start=1):
            username_var = tk.StringVar(value=user.username)
            password_var = tk.StringVar(value=user.password)
            role_var = tk.StringVar(value=user._type)
            team_var = tk.StringVar(value=team_names.get(user.team_id or "", ""))

            ttk.Entry(table, textvariable=username_var, width=ENTRY_WIDTH_USERNAME).grid(row=i, column=0, **PADDING_SMALL)
            ttk.Entry(table, textvariable=password_var, width=ENTRY_WIDTH_USERNAME).grid(row=i, column=1, **PADDING_SMALL)

            role_combo = ttk.Combobox(table, textvariable=role_var, values=[ROLE_USER, ROLE_MANAGER, ROLE_ADMIN],
                                     state=STATE_READONLY, width=COMBOBOX_WIDTH_SHORT)
            role_combo.grid(row=i, column=2, **PADDING_SMALL)

            team_options = [""] + [t.name for t in teams]
            team_combo = ttk.Combobox(table, textvariable=team_var, values=team_options,
                                     state=STATE_READONLY, width=COMBOBOX_WIDTH_MEDIUM)
            team_combo.grid(row=i, column=3, **PADDING_SMALL)

            if isinstance(user, (Manager, Admin)):
                team_combo["state"] = STATE_DISABLED
                team_var.set("")

            delete_var = tk.BooleanVar(value=False)
            ttk.Checkbutton(table, variable=delete_var).grid(row=i, column=4, **PADDING_SMALL)

            self.rows.append({
                "user": user,
                "username": username_var,
                "password": password_var,
                "role": role_var,
                "team": team_var,
                "delete": delete_var,
            })

        # New user section
        separator = len(users) + 1
        ttk.Separator(table, orient="horizontal").grid(row=separator, column=0, columnspan=5, sticky="ew", pady=10)

        new_row = separator + 1
        new_section = ttk.LabelFrame(table, text="Add New User", padding=(10, 10, 10, 10))
        new_section.grid(row=new_row, column=0, columnspan=5, sticky="ew", **PADDING_MEDIUM)

        self.new_username = tk.StringVar()
        self.new_password = tk.StringVar()
        self.new_role = tk.StringVar(value=ROLE_USER)
        self.new_team = tk.StringVar(value="")

        ttk.Label(new_section, text="Username:").grid(row=0, column=0, sticky="e", **PADDING_SMALL)
        ttk.Entry(new_section, textvariable=self.new_username, width=ENTRY_WIDTH_USERNAME).grid(row=0, column=1, sticky="w", **PADDING_SMALL)
        
        ttk.Label(new_section, text="Password:").grid(row=1, column=0, sticky="e", **PADDING_SMALL)
        ttk.Entry(new_section, textvariable=self.new_password, width=ENTRY_WIDTH_USERNAME).grid(row=1, column=1, sticky="w", **PADDING_SMALL)
        
        ttk.Label(new_section, text="Role:").grid(row=2, column=0, sticky="e", **PADDING_SMALL)
        ttk.Combobox(new_section, textvariable=self.new_role, values=[ROLE_USER, ROLE_MANAGER, ROLE_ADMIN],
                    state=STATE_READONLY, width=COMBOBOX_WIDTH_SHORT).grid(row=2, column=1, sticky="w", **PADDING_SMALL)
        
        ttk.Label(new_section, text="Team:").grid(row=3, column=0, sticky="e", **PADDING_SMALL)
        team_options = [""] + [t.name for t in teams]
        self.new_team_combo = ttk.Combobox(new_section, textvariable=self.new_team, values=team_options,
                                          state=STATE_READONLY, width=COMBOBOX_WIDTH_MEDIUM)
        self.new_team_combo.grid(row=3, column=1, sticky="w", **PADDING_SMALL)

        def on_new_role_change(_event: tk.Event | None = None) -> None:
            if self.new_role.get() in (ROLE_MANAGER, ROLE_ADMIN):
                self.new_team.set("")
                self.new_team_combo["state"] = STATE_DISABLED
            else:
                self.new_team_combo["state"] = STATE_READONLY

        self.new_role.trace_add("write", lambda *_: on_new_role_change())

        # Error container
        error_container = tk.Frame(self.app.frame, height=60)
        error_container.grid(row=1, column=0, sticky="ew", **PADDING_MEDIUM)
        error_container.grid_propagate(False)
        
        self.errors_var = tk.StringVar()
        ttk.Label(error_container, textvariable=self.errors_var, foreground="red", wraplength=600).pack(expand=True)

        # Button container
        button_frame = tk.Frame(self.app.frame)
        button_frame.grid(row=2, column=0, **PADDING_MEDIUM)
        ttk.Button(button_frame, text="Save Changes", command=self._save, width=BUTTON_WIDTH_WIDE).pack()

    def _save(self) -> None:
        """Save user changes and additions."""
        errors: list[str] = []
        teams = cast(list[Team], Team.get_all())
        team_id_by_name = {t.name: t.id for t in teams}

        role_map: dict[str, type[User]] = {
            ROLE_USER: User,
            ROLE_MANAGER: Manager,
            ROLE_ADMIN: Admin,
        }

        usernames: list[str] = []

        # Validate existing users
        for i, row in enumerate(self.rows, start=1):
            if row["delete"].get():
                continue
            errors.extend(validate_user_row(
                row["username"].get(),
                row["password"].get(),
                i
            ))
            usernames.append(row["username"].get())

        # Check new user
        new_username = self.new_username.get().strip()
        new_password = self.new_password.get().strip()
        adding_new = bool(new_username or new_password)

        if adding_new:
            errors.extend(validate_new_user(new_username, new_password, usernames))
            usernames.append(new_username)

        # Check for duplicates
        errors.extend(check_duplicate_values(usernames, "username"))

        if errors:
            self.errors_var.set("\n".join(errors))
            return

        # Check for cascade delete issues using pure function
        users_to_delete = [row["user"].id for row in self.rows if row["delete"].get()]
        
        if users_to_delete:
            teams = cast(list[Team], Team.get_all())
            team_data = [(t.name, t.manager_id) for t in teams]
            
            shifts = cast(list[Shift], Shift.get_all())
            shift_data = [
                (row["user"].username, row["user"].id)
                for row in self.rows
                if any(s.user_id == row["user"].id for s in shifts)
            ]
            
            errors.extend(validate_cascade_delete_users(users_to_delete, team_data, shift_data))
        
        if errors:
            self.errors_var.set("\n".join(errors))
            return

        # Clear storage
        for cls in User.siblings():
            cls._storage.pop(cls._type, None)

        # Update existing users
        for row in self.rows:
            if row["delete"].get():
                continue

            user = row["user"]
            new_role_cls = role_map[row["role"].get()]
            team_name = row["team"].get()

            # Managers/admins can't be team members
            if new_role_cls in (Manager, Admin):
                team_id = ""
            else:
                team_id = team_id_by_name.get(team_name, "") if team_name else ""

            clean_username = sanitize_input(row["username"].get().strip())
            password_value = row["password"].get().strip()
            # Only hash if password changed (not already hashed)
            if password_value != user.password:
                password_value = hash_password(password_value)
            
            updated = new_role_cls(
                id=user.id,
                username=clean_username,
                password=password_value,
                team_id=team_id,
            )
            new_role_cls.add(updated)

        # Add new user
        if adding_new:
            new_role_cls = role_map[self.new_role.get()]
            team_name = self.new_team.get()

            if new_role_cls in (Manager, Admin):
                team_id = ""
            else:
                team_id = team_id_by_name.get(team_name, "") if team_name else ""

            clean_new_username = sanitize_input(new_username)
            hashed_new_password = hash_password(new_password)
            
            new_user = new_role_cls(
                id=str(uuid4()),
                username=clean_new_username,
                password=hashed_new_password,
                team_id=team_id,
            )
            new_role_cls.add(new_user)

        User.save()

        # Check if current user was deleted
        if self.app.user:
            all_ids = {u.id for u in cast(list[User], User.get_all_siblings())}
            if self.app.user.id not in all_ids:
                self.app.sign_out()
                return

        self.app.navigate(AdminPage(self.app))()


class TeamsPage(Page):
    """Page for managing teams and their members."""
    
    title = "Teams"

    def render(self) -> None:
        """Render team management interface."""
        teams = cast(list[Team], Team.get_all())
        users = cast(list[User], User.get_all_siblings())
        user_map = {u.id: u.username for u in users}

        manager_options = [u.username for u in users if isinstance(u, (Manager, Admin))]
        non_managers = [u for u in users if not isinstance(u, (Manager, Admin))]

        # Table container with scrollbar
        table_container = tk.Frame(self.app.frame)
        table_container.grid(row=0, column=0, sticky="nsew", **PADDING_MEDIUM)
        table_container.grid_rowconfigure(0, weight=1)
        table_container.grid_columnconfigure(0, weight=1)
        
        canvas = tk.Canvas(table_container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=canvas.yview)
        
        table = tk.Frame(canvas)
        table.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        
        canvas.create_window((0, 0), window=table, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Table headers
        header_frame = tk.Frame(table, relief="raised", borderwidth=1)
        header_frame.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 5))
        
        headers = ["Team Name", "Manager", "Members", "Delete"]
        for col, h in enumerate(headers):
            ttk.Label(header_frame, text=h, font=("", 10, "bold")).grid(row=0, column=col, **PADDING)

        self.rows: list[dict[str, Any]] = []

        # Existing teams
        for i, team in enumerate(teams, start=1):
            name_var = tk.StringVar(value=team.name)
            manager_var = tk.StringVar(value=user_map.get(team.manager_id, ""))

            ttk.Entry(table, textvariable=name_var, width=ENTRY_WIDTH_NAME).grid(row=i, column=0, **PADDING_SMALL)
            ttk.Combobox(table, textvariable=manager_var, values=manager_options, state=STATE_READONLY,
                        width=COMBOBOX_WIDTH_MEDIUM).grid(row=i, column=1, **PADDING_SMALL)

            # Member checkboxes in grid layout
            member_frame = tk.Frame(table)
            member_frame.grid(row=i, column=2, **PADDING_SMALL, sticky="w")

            member_vars: list[tuple[str, tk.BooleanVar]] = []
            for idx, u in enumerate(non_managers):
                var = tk.BooleanVar(value=u.team_id == team.id)
                member_vars.append((u.id, var))
                ttk.Checkbutton(member_frame, text=u.username, variable=var).grid(
                    row=idx // 3, column=idx % 3, sticky="w", padx=5, pady=2
                )

            delete_var = tk.BooleanVar(value=False)
            ttk.Checkbutton(table, variable=delete_var).grid(row=i, column=3, **PADDING_SMALL)

            self.rows.append({
                "team": team,
                "name": name_var,
                "manager": manager_var,
                "members": member_vars,
                "delete": delete_var,
            })

        # New team section
        separator = len(teams) + 1
        ttk.Separator(table, orient="horizontal").grid(row=separator, column=0, columnspan=4, sticky="ew", pady=10)

        new_row = separator + 1
        new_section = ttk.LabelFrame(table, text="Add New Team", padding=(10, 10, 10, 10))
        new_section.grid(row=new_row, column=0, columnspan=4, sticky="ew", **PADDING_MEDIUM)

        self.new_name = tk.StringVar()
        self.new_manager = tk.StringVar()
        self.new_members: list[tuple[str, tk.BooleanVar]] = []

        ttk.Label(new_section, text="Team Name:").grid(row=0, column=0, sticky="e", **PADDING_SMALL)
        ttk.Entry(new_section, textvariable=self.new_name, width=ENTRY_WIDTH_NAME).grid(row=0, column=1, sticky="w", **PADDING_SMALL)
        
        ttk.Label(new_section, text="Manager:").grid(row=1, column=0, sticky="e", **PADDING_SMALL)
        ttk.Combobox(new_section, textvariable=self.new_manager, values=manager_options, state=STATE_READONLY,
                    width=COMBOBOX_WIDTH_MEDIUM).grid(row=1, column=1, sticky="w", **PADDING_SMALL)

        ttk.Label(new_section, text="Members:").grid(row=2, column=0, sticky="ne", **PADDING_SMALL)
        new_member_frame = tk.Frame(new_section)
        new_member_frame.grid(row=2, column=1, sticky="w", **PADDING_SMALL)
        
        for idx, u in enumerate(non_managers):
            var = tk.BooleanVar(value=False)
            self.new_members.append((u.id, var))
            ttk.Checkbutton(new_member_frame, text=u.username, variable=var).grid(
                row=idx // 3, column=idx % 3, sticky="w", padx=5, pady=2
            )

        # Error container
        error_container = tk.Frame(self.app.frame, height=60)
        error_container.grid(row=1, column=0, sticky="ew", **PADDING_MEDIUM)
        error_container.grid_propagate(False)
        
        self.errors_var = tk.StringVar()
        ttk.Label(error_container, textvariable=self.errors_var, foreground="red", wraplength=600).pack(expand=True)

        # Button container
        button_frame = tk.Frame(self.app.frame)
        button_frame.grid(row=2, column=0, **PADDING_MEDIUM)
        ttk.Button(button_frame, text="Save Changes", command=self._save, width=BUTTON_WIDTH_WIDE).pack()

    def _save(self) -> None:
        """Save team changes and additions."""
        errors: list[str] = []
        users = cast(list[User], User.get_all_siblings())
        username_to_id = {u.username: u.id for u in users}

        team_names: list[str] = []

        # Validate existing teams
        for i, row in enumerate(self.rows, start=1):
            if row["delete"].get():
                continue
            errors.extend(validate_team_row(
                row["name"].get().strip(),
                row["manager"].get(),
                i
            ))
            team_names.append(row["name"].get().strip())

        # Check new team
        new_name = self.new_name.get().strip()
        new_manager = self.new_manager.get()
        adding_new = bool(new_name or new_manager)

        if adding_new:
            errors.extend(validate_new_team(new_name, new_manager, team_names))
            team_names.append(new_name)

        # Check for duplicates
        errors.extend(check_duplicate_values(team_names, "team name"))

        if errors:
            self.errors_var.set("\n".join(errors))
            return

        # Clear team storage
        Team._storage.pop(Team._type, None)

        user_team_map: dict[str, str | None] = {u.id: None for u in users}

        # Update existing teams
        for row in self.rows:
            if row["delete"].get():
                continue

            team = row["team"]
            manager_id = username_to_id.get(row["manager"].get(), "")

            clean_name = sanitize_input(row["name"].get().strip())
            updated = Team(
                id=team.id,
                name=clean_name,
                manager_id=manager_id,
            )
            Team.add(updated)

            for user_id, var in row["members"]:
                if var.get():
                    user_team_map[user_id] = team.id

        # Add new team
        if adding_new:
            new_id = str(uuid4())
            manager_id = username_to_id.get(new_manager, "")

            clean_new_name = sanitize_input(new_name)
            new_team = Team(
                id=new_id,
                name=clean_new_name,
                manager_id=manager_id,
            )
            Team.add(new_team)

            for user_id, var in self.new_members:
                if var.get():
                    user_team_map[user_id] = new_id

        # Update user team assignments - managers/admins always get empty team_id
        for cls in User.siblings():
            updated_users = []
            for u in cast(list[User], cls.get_all()):
                if isinstance(u, (Manager, Admin)):
                    u.team_id = ""
                else:
                    u.team_id = user_team_map.get(u.id) or ""
                updated_users.append(u)
            cls._storage[cls._type] = updated_users

        Team.save()
        User.save()

        self.app.navigate(TeamsPage(self.app))()


class ShiftsPage(Page):
    """Page for managing work shifts."""
    
    title = "Shifts"

    def render(self) -> None:
        """Render shift management interface."""
        user = self.app.user
        if not user:
            ttk.Label(self.app.frame, text="Please log in").grid(row=0, column=0, **PADDING)
            return

        teams = cast(list[Team], Team.get_all())
        users = cast(list[User], User.get_all_siblings())
        shifts = cast(list[Shift], Shift.get_all())
        user_map = {u.id: u.username for u in users}

        # Determine which users this person can manage shifts for
        if isinstance(user, Admin):
            managed_user_ids = {u.id for u in users}
        elif isinstance(user, Manager):
            managed_teams = [t for t in teams if t.manager_id == user.id]
            managed_user_ids: set[str] = set()
            for t in managed_teams:
                for m in t.get_members():
                    managed_user_ids.add(m.id)
        else:
            managed_user_ids = {user.id}

        managed_shifts = [s for s in shifts if s.user_id in managed_user_ids]
        assignable_users = [u for u in users if u.id in managed_user_ids]
        assignable_names = [u.username for u in assignable_users]
        username_to_id = {u.username: u.id for u in assignable_users}

        if not assignable_users:
            ttk.Label(self.app.frame, text="No users to assign shifts to.").grid(row=0, column=0, **PADDING)
            return

        # Table container with scrollbar
        table_container = tk.Frame(self.app.frame)
        table_container.grid(row=0, column=0, sticky="nsew", **PADDING_MEDIUM)
        table_container.grid_rowconfigure(0, weight=1)
        table_container.grid_columnconfigure(0, weight=1)
        
        canvas = tk.Canvas(table_container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=canvas.yview)
        
        table = tk.Frame(canvas)
        table.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        
        canvas.create_window((0, 0), window=table, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Table headers
        header_frame = tk.Frame(table, relief="raised", borderwidth=1)
        header_frame.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 5))
        
        headers = ["User", "Start Date", "End Date", "Delete"]
        for col, h in enumerate(headers):
            ttk.Label(header_frame, text=h, font=("", 10, "bold")).grid(row=0, column=col, **PADDING)

        self.rows: list[dict[str, Any]] = []

        # For regular users, lock the user column to themselves
        is_regular = not isinstance(user, (Manager, Admin))

        # Existing shifts
        for i, shift in enumerate(managed_shifts, start=1):
            user_var = tk.StringVar(value=user_map.get(shift.user_id, "?"))
            start_var = tk.StringVar(value=shift.start)
            end_var = tk.StringVar(value=shift.end)

            if is_regular:
                ttk.Label(table, text=user_var.get(), width=COMBOBOX_WIDTH_MEDIUM).grid(row=i, column=0, **PADDING_SMALL)
            else:
                ttk.Combobox(table, textvariable=user_var, values=assignable_names, state=STATE_READONLY,
                           width=COMBOBOX_WIDTH_MEDIUM).grid(row=i, column=0, **PADDING_SMALL)

            ttk.Entry(table, textvariable=start_var, width=ENTRY_WIDTH_DATE).grid(row=i, column=1, **PADDING_SMALL)
            ttk.Entry(table, textvariable=end_var, width=ENTRY_WIDTH_DATE).grid(row=i, column=2, **PADDING_SMALL)

            delete_var = tk.BooleanVar(value=False)
            ttk.Checkbutton(table, variable=delete_var).grid(row=i, column=3, **PADDING_SMALL)

            self.rows.append({
                "shift": shift,
                "user": user_var,
                "start": start_var,
                "end": end_var,
                "delete": delete_var,
            })

        # New shift section
        separator = len(managed_shifts) + 1
        ttk.Separator(table, orient="horizontal").grid(row=separator, column=0, columnspan=4, sticky="ew", pady=10)

        new_row = separator + 1
        new_section = ttk.LabelFrame(table, text="Add New Shift", padding=(10, 10, 10, 10))
        new_section.grid(row=new_row, column=0, columnspan=4, sticky="ew", **PADDING_MEDIUM)

        self.new_user = tk.StringVar()
        self.new_start = tk.StringVar()
        self.new_end = tk.StringVar()

        ttk.Label(new_section, text="User:").grid(row=0, column=0, sticky="e", **PADDING_SMALL)
        if is_regular:
            self.new_user.set(user.username)
            ttk.Label(new_section, text=user.username).grid(row=0, column=1, sticky="w", **PADDING_SMALL)
        else:
            ttk.Combobox(new_section, textvariable=self.new_user, values=assignable_names, state=STATE_READONLY,
                        width=COMBOBOX_WIDTH_MEDIUM).grid(row=0, column=1, sticky="w", **PADDING_SMALL)

        ttk.Label(new_section, text="Start Date:").grid(row=1, column=0, sticky="e", **PADDING_SMALL)
        ttk.Entry(new_section, textvariable=self.new_start, width=ENTRY_WIDTH_DATE).grid(row=1, column=1, sticky="w", **PADDING_SMALL)
        
        ttk.Label(new_section, text="End Date:").grid(row=2, column=0, sticky="e", **PADDING_SMALL)
        ttk.Entry(new_section, textvariable=self.new_end, width=ENTRY_WIDTH_DATE).grid(row=2, column=1, sticky="w", **PADDING_SMALL)
        
        ttk.Label(new_section, text=DATE_FORMAT_HINT, font=("", 9), foreground="grey").grid(
            row=3, column=0, columnspan=2, sticky="w", **PADDING_SMALL
        )

        # Error container
        error_container = tk.Frame(self.app.frame, height=60)
        error_container.grid(row=1, column=0, sticky="ew", **PADDING_MEDIUM)
        error_container.grid_propagate(False)
        
        self.errors_var = tk.StringVar()
        ttk.Label(error_container, textvariable=self.errors_var, foreground="red", wraplength=600).pack(expand=True)

        self.username_to_id = username_to_id
        self.managed_user_ids = managed_user_ids

        # Button container
        button_frame = tk.Frame(self.app.frame)
        button_frame.grid(row=2, column=0, **PADDING_MEDIUM)
        ttk.Button(button_frame, text="Save Changes", command=self._save, width=BUTTON_WIDTH_WIDE).pack()

    def _save(self) -> None:
        """Save shift changes and additions."""
        errors: list[str] = []

        # Validate existing shifts using pure function
        for i, row in enumerate(self.rows, start=1):
            if row["delete"].get():
                continue
            errors.extend(validate_shift_row(
                row["user"].get(),
                row["start"].get(),
                row["end"].get(),
                i
            ))

        # Check new shift using pure function
        new_user = self.new_user.get()
        new_start = self.new_start.get().strip()
        new_end = self.new_end.get().strip()
        adding_new = bool(new_start or new_end)

        if adding_new:
            errors.extend(validate_new_shift(new_user, new_start, new_end))

        if errors:
            self.errors_var.set("\n".join(errors))
            return

        # Preserve unmanaged shifts
        all_shifts = cast(list[Shift], Shift.get_all())
        unmanaged = [s for s in all_shifts if s.user_id not in self.managed_user_ids]

        Shift._storage.pop(Shift._type, None)

        for s in unmanaged:
            Shift.add(s)

        # Update existing shifts
        for row in self.rows:
            if row["delete"].get():
                continue
            shift = row["shift"]
            user_id = self.username_to_id.get(row["user"].get(), shift.user_id) or shift.user_id
            updated = Shift(
                id=shift.id,
                user_id=user_id,
                start=row["start"].get().strip(),
                end=row["end"].get().strip(),
            )
            Shift.add(updated)

        # Add new shift
        if adding_new:
            user_id = self.username_to_id.get(new_user, "")
            new_shift = Shift(
                id=str(uuid4()),
                user_id=user_id,
                start=new_start,
                end=new_end,
            )
            Shift.add(new_shift)

        Shift.save()

        self.app.navigate(ShiftsPage(self.app))()

