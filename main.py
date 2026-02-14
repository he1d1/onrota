#!/usr/bin/env python3
"""
Onrota - Shift Management Application

Entry point for the Onrota application.
This application manages user shifts, teams, and schedules using a tkinter GUI.

Architecture:
- models.py: Data models and persistence layer
- utils.py: Utility functions and constants
- pages.py: UI page classes
- app.py: Main application class
- main.py: Entry point (this file)

Usage:
    python3 main.py
"""

from app import App


def main() -> None:
    """Main entry point for the application."""
    app = App()
    app.run()


if __name__ == "__main__":
    main()
