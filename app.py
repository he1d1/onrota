"""
Main application class for the Onrota application.
Handles window management, navigation, and user session.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from models import User, Admin, Manager
from pages import Page, RotaSelectPage, HomePage, AdminPage, TeamsPage, ShiftsPage, LoginPage, RegisterPage
from utils import MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT


class App:
    """
    Main application class managing the tkinter window and navigation.
    
    Attributes:
        root: Main tkinter window
        frame: Current content frame
        current_page: Currently displayed page
        history: Navigation history stack
        user: Currently logged-in user (None if not logged in)
    """
    
    def __init__(self) -> None:
        """Initialize the application window and start with RotaSelectPage."""
        self.root = tk.Tk()
        self.root.title("Onrota")
        self.root.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        
        # Configure root grid for responsive layout
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        
        self.frame = tk.Frame(self.root)
        self.current_page: Page
        self.history: list[Page] = []

        self.user: User | None = None

        self.navigate(RotaSelectPage(self))()

    def navigate(self, page: Page):
        """
        Create a navigation function for the given page.
        
        Args:
            page: Page instance to navigate to
            
        Returns:
            Function that performs the navigation when called
        """
        def go():
            self.current_page = page
            if not page.disable_history:
                self.history.append(page)
            self._render(page)
        return go

    def back(self) -> None:
        """Navigate to the previous page in history."""
        if len(self.history) <= 1:
            return
        self.history.pop()
        self._render(self.history[-1])

    def home(self) -> None:
        """Navigate to the home page."""
        self.navigate(HomePage(self))()

    def sign_out(self) -> None:
        """Sign out the current user and re-render the page."""
        self.user = None
        self._render(self.current_page)

    def _render(self, page: Page) -> None:
        """
        Render the given page with navigation bar.
        
        Args:
            page: Page instance to render
        """
        # Clear existing content
        for child in self.root.winfo_children():
            child.destroy()

        # Create wrapper frame with grid configuration
        wrapper = tk.Frame(self.root)
        wrapper.grid(sticky="nsew")
        wrapper.grid_rowconfigure(1, weight=1)
        wrapper.grid_columnconfigure(0, weight=1)

        # Navigation bar
        nav_bar = tk.Frame(wrapper, relief="raised", borderwidth=1)
        nav_bar.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        nav_bar.grid_columnconfigure(2, weight=1)

        # Navigation group - Back/Home
        nav_group = tk.Frame(nav_bar)
        nav_group.grid(row=0, column=0, sticky="w", padx=8, pady=5)
        
        back_state = "normal" if len(self.history) > 1 and not self.current_page.disable_nav else "disabled"
        ttk.Button(nav_group, text="Back", command=self.back, state=back_state, width=8).pack(side="left", padx=(0, 5))
        
        nav_state = "disabled" if self.current_page.disable_nav else "normal"
        home_state = "disabled" if self.current_page.disable_nav or isinstance(self.current_page, HomePage) else "normal"
        ttk.Button(nav_group, text="Home", command=self.home, state=home_state, width=8).pack(side="left")
        
        # Page title - centered
        ttk.Label(nav_bar, text=page.title, font=("", 11, "bold"), anchor="center").grid(
            row=0, column=2, sticky="ew", padx=10
        )

        # User-specific navigation buttons - right side
        user_nav = tk.Frame(nav_bar)
        user_nav.grid(row=0, column=3, sticky="e", padx=8, pady=5)
        
        if self.user:
            col = 0
            if isinstance(self.user, Admin):
                ttk.Button(user_nav, text="Admin", command=self.navigate(AdminPage(self)), width=8).grid(
                    row=0, column=col, padx=2
                )
                col += 1
            if isinstance(self.user, (Manager, Admin)):
                ttk.Button(user_nav, text="Teams", command=self.navigate(TeamsPage(self)), width=8).grid(
                    row=0, column=col, padx=2
                )
                col += 1
            ttk.Button(user_nav, text="Shifts", command=self.navigate(ShiftsPage(self)), width=8).grid(
                row=0, column=col, padx=2
            )
            col += 1
            
            # Separator before sign out
            ttk.Separator(user_nav, orient="vertical").grid(row=0, column=col, sticky="ns", padx=8)
            col += 1
            
            ttk.Button(user_nav, text="Sign Out", command=self.sign_out, state=nav_state, width=10).grid(
                row=0, column=col, padx=2
            )
        else:
            ttk.Button(user_nav, text="Register", command=self.navigate(RegisterPage(self)), state=nav_state, width=10).grid(
                row=0, column=0, padx=2
            )
            ttk.Button(user_nav, text="Log In", command=self.navigate(LoginPage(self)), state=nav_state, width=10).grid(
                row=0, column=1, padx=2
            )

        # Content frame with grid configuration for expansion
        self.frame = tk.Frame(wrapper)
        self.frame.grid(row=1, column=0, sticky="nsew")
        
        # Configure frame grid to expand for calendar page
        self.frame.grid_rowconfigure(0, weight=1)
        self.frame.grid_columnconfigure(0, weight=1)
        
        page.render()

    def run(self) -> None:
        """Start the tkinter main event loop."""
        self.root.mainloop()
