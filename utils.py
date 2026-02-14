"""
Utility functions and constants for the Onrota application.
Includes security functions and UI constants.
"""

import hashlib
import re
import os
from typing import TypedDict


class Padding(TypedDict):
    """Type definition for tkinter padding parameters."""
    padx: int
    pady: int


# UI Constants - Spacing
PADDING_SMALL: Padding = {"padx": 3, "pady": 3}
PADDING: Padding = {"padx": 8, "pady": 8}
PADDING_MEDIUM: Padding = {"padx": 8, "pady": 8}
PADDING_LARGE: Padding = {"padx": 15, "pady": 15}
PADDING_SECTION: Padding = {"padx": 20, "pady": 20}

# Legacy padding for backward compatibility
PADDING_LEGACY: Padding = {"padx": 5, "pady": 5}

# Role Constants
ROLE_USER: str = "user"
ROLE_MANAGER: str = "manager"
ROLE_ADMIN: str = "admin"

# Date Format
DATE_FORMAT: str = "YYYY-MM-DD"
DATE_FORMAT_HINT: str = "Dates as YYYY-MM-DD"

# UI Dimensions - Entry Fields
ENTRY_WIDTH_DATE: int = 12
ENTRY_WIDTH_USERNAME: int = 25
ENTRY_WIDTH_NAME: int = 30
ENTRY_WIDTH_STANDARD: int = 40
ENTRY_WIDTH_DESCRIPTION: int = 50

# UI Dimensions - Combobox
COMBOBOX_WIDTH_SHORT: int = 12
COMBOBOX_WIDTH_MEDIUM: int = 18
COMBOBOX_WIDTH_LONG: int = 25

# UI Dimensions - Calendar
CALENDAR_CELL_WIDTH: int = 120
CALENDAR_CELL_HEIGHT: int = 80
CALENDAR_DAY_HEADER_WIDTH: int = 17

# UI Dimensions - Buttons
BUTTON_WIDTH_STANDARD: int = 10
BUTTON_WIDTH_WIDE: int = 15

# Window Dimensions
MIN_WINDOW_WIDTH: int = 900
MIN_WINDOW_HEIGHT: int = 600

# Grid Layout Constants
GRID_COL_USERNAME: int = 0
GRID_COL_PASSWORD: int = 1
GRID_COL_ROLE: int = 2
GRID_COL_TEAM: int = 3
GRID_COL_DELETE: int = 4

# Button States
STATE_NORMAL: str = "normal"
STATE_DISABLED: str = "disabled"
STATE_READONLY: str = "readonly"

# Input Length Limits
USERNAME_MIN_LENGTH: int = 2
USERNAME_MAX_LENGTH: int = 50
PASSWORD_MIN_LENGTH: int = 6
PASSWORD_MAX_LENGTH: int = 100
TEAM_NAME_MIN_LENGTH: int = 2
TEAM_NAME_MAX_LENGTH: int = 100


# Security Functions

def hash_password(password: str) -> str:
    """
    Hash a password using SHA-256 with salt.
    
    Args:
        password: Plain text password to hash
        
    Returns:
        64-character hexadecimal hash string
        
    Note:
        In production, use bcrypt or argon2 with per-user random salts.
    """
    salt = "onrota_salt_2026"  # In production, use per-user random salts
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    """
    Verify a password against its hash.
    
    Args:
        password: Plain text password to verify
        hashed: Stored password hash
        
    Returns:
        True if password matches hash, False otherwise
    """
    return hash_password(password) == hashed


def sanitize_input(text: str) -> str:
    """
    Sanitize user input to prevent CSV injection and other issues.
    
    Args:
        text: Raw user input string
        
    Returns:
        Sanitized string safe for storage and display
        
    Security measures:
        - Removes leading/trailing whitespace
        - Removes potentially dangerous characters
        - Prevents CSV injection by removing leading special characters
        - Allows: alphanumeric, spaces, hyphens, underscores, dots, @
    """
    # Remove leading/trailing whitespace
    text = text.strip()
    
    # Remove or escape potentially dangerous characters
    # Allow alphanumeric, spaces, hyphens, underscores, and basic punctuation
    text = re.sub(r'[^\w\s\-_.@]', '', text)
    
    # Prevent CSV injection by removing leading special characters
    if text and text[0] in ['=', '+', '-', '@']:
        text = text[1:]
    
    return text


# Validation Functions

def validate_required(value: str, field_name: str) -> list[str]:
    """
    Validate that a required field is not empty.
    
    Args:
        value: Field value to validate
        field_name: Name of the field for error messages
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    if not value.strip():
        errors.append(f"{field_name} is required")
    return errors


def validate_unique(value: str, existing_values: list[str], field_name: str) -> list[str]:
    """
    Validate that a value is unique among existing values.
    
    Args:
        value: Value to check for uniqueness
        existing_values: List of existing values
        field_name: Name of the field for error messages
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    if value in existing_values:
        errors.append(f"{field_name} already exists")
    return errors


def validate_password_match(password: str, confirm: str) -> list[str]:
    """
    Validate that password and confirmation match.
    
    Args:
        password: Password value
        confirm: Confirmation value
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    if password != confirm:
        errors.append("Passwords do not match")
    return errors


def validate_length(value: str, field_name: str, min_length: int = 0, max_length: int = 1000) -> list[str]:
    """
    Validate that a string is within specified length bounds.
    
    Args:
        value: String to validate
        field_name: Name of the field for error messages
        min_length: Minimum allowed length (default: 0)
        max_length: Maximum allowed length (default: 1000)
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    length = len(value.strip())
    
    if length < min_length:
        errors.append(f"{field_name} must be at least {min_length} characters")
    if length > max_length:
        errors.append(f"{field_name} must be at most {max_length} characters")
    
    return errors


def validate_password_strength(password: str) -> list[str]:
    """
    Validate password strength requirements.
    
    Args:
        password: Password to validate
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    
    if len(password) < PASSWORD_MIN_LENGTH:
        errors.append(f"Password must be at least {PASSWORD_MIN_LENGTH} characters")
    
    if len(password) > PASSWORD_MAX_LENGTH:
        errors.append(f"Password must be at most {PASSWORD_MAX_LENGTH} characters")
    
    # Check for at least one letter and one number (basic strength check)
    has_letter = any(c.isalpha() for c in password)
    has_number = any(c.isdigit() for c in password)
    
    if not has_letter:
        errors.append("Password must contain at least one letter")
    if not has_number:
        errors.append("Password must contain at least one number")
    
    return errors


# Composite Validation Functions (for complete form validation)

def validate_registration_form(username: str, password: str, confirm: str, existing_usernames: list[str]) -> list[str]:
    """
    Validate complete registration form.
    Pure function with no side effects.
    
    Args:
        username: Username to validate
        password: Password to validate
        confirm: Password confirmation
        existing_usernames: List of existing usernames to check against
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    
    # Validate username
    errors.extend(validate_required(username, "Username"))
    if username:
        errors.extend(validate_length(username, "Username", USERNAME_MIN_LENGTH, USERNAME_MAX_LENGTH))
        if not errors:  # Only check uniqueness if username is valid
            errors.extend(validate_unique(username, existing_usernames, "Username"))
    
    # Validate password
    errors.extend(validate_required(password, "Password"))
    if password:
        errors.extend(validate_password_strength(password))
    
    errors.extend(validate_required(confirm, "Confirm password"))
    
    # Validate password match
    if password and confirm:
        errors.extend(validate_password_match(password, confirm))
    
    return errors


def validate_login_form(username: str, password: str) -> list[str]:
    """
    Validate login form.
    Pure function with no side effects.
    
    Args:
        username: Username to validate
        password: Password to validate
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    
    errors.extend(validate_required(username, "Username"))
    errors.extend(validate_required(password, "Password"))
    
    return errors


def validate_user_row(username: str, password: str, row_num: int) -> list[str]:
    """
    Validate a user row in admin page.
    Pure function with no side effects.
    
    Args:
        username: Username to validate
        password: Password to validate
        row_num: Row number for error messages
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    
    if not username.strip():
        errors.append(f"Row {row_num}: username is required")
    if not password.strip():
        errors.append(f"Row {row_num}: password is required")
    
    return errors


def validate_new_user(username: str, password: str, existing_usernames: list[str]) -> list[str]:
    """
    Validate new user creation in admin page.
    Pure function with no side effects.
    
    Args:
        username: Username to validate
        password: Password to validate
        existing_usernames: List of existing usernames
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    
    if not username:
        errors.append("New user: username is required")
    if not password:
        errors.append("New user: password is required")
    if username in existing_usernames:
        errors.append("New user: username already taken")
    
    return errors


def validate_team_row(name: str, manager: str, row_num: int) -> list[str]:
    """
    Validate a team row in teams page.
    Pure function with no side effects.
    
    Args:
        name: Team name to validate
        manager: Manager name to validate
        row_num: Row number for error messages
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    
    if not name.strip():
        errors.append(f"Row {row_num}: team name is required")
    if not manager:
        errors.append(f"Row {row_num}: manager is required")
    
    return errors


def validate_new_team(name: str, manager: str, existing_names: list[str]) -> list[str]:
    """
    Validate new team creation.
    Pure function with no side effects.
    
    Args:
        name: Team name to validate
        manager: Manager name to validate
        existing_names: List of existing team names
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    
    if not name:
        errors.append("New team: name is required")
    if not manager:
        errors.append("New team: manager is required")
    if name in existing_names:
        errors.append("New team: name already taken")
    
    return errors


def validate_shift_row(user: str, start: str, end: str, row_num: int) -> list[str]:
    """
    Validate a shift row in shifts page.
    Pure function with no side effects.
    
    Args:
        user: User name to validate
        start: Start date to validate
        end: End date to validate
        row_num: Row number for error messages
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    
    errors.extend(validate_required(user, f"Row {row_num}: user"))
    errors.extend(validate_date_range(start, end, f"Row {row_num}"))
    
    return errors


def validate_new_shift(user: str, start: str, end: str) -> list[str]:
    """
    Validate new shift creation.
    Pure function with no side effects.
    
    Args:
        user: User name to validate
        start: Start date to validate
        end: End date to validate
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    
    errors.extend(validate_required(user, "New shift: user"))
    errors.extend(validate_required(start, "New shift: start date"))
    errors.extend(validate_required(end, "New shift: end date"))
    
    if start and end:
        errors.extend(validate_date_range(start, end, "New shift"))
    
    return errors


def check_duplicate_values(values: list[str], field_name: str) -> list[str]:
    """
    Check for duplicate values in a list.
    Pure function with no side effects.
    
    Args:
        values: List of values to check
        field_name: Name of field for error messages
        
    Returns:
        List of error messages (empty if no duplicates)
    """
    errors: list[str] = []
    seen: set[str] = set()
    
    for value in values:
        if value in seen:
            errors.append(f"Duplicate {field_name}: {value}")
        seen.add(value)
    
    return errors


def validate_directory_path(path: str) -> bool:
    """
    Validate that a path is a valid directory.
    Pure function with no side effects.
    
    Args:
        path: Directory path to validate
        
    Returns:
        True if path is a valid directory, False otherwise
    """
    return bool(path and os.path.isdir(path))


def validate_cascade_delete_users(user_ids_to_delete: list[str], teams: list[tuple[str, str]], shifts: list[tuple[str, str]]) -> list[str]:
    """
    Validate that users can be safely deleted without breaking referential integrity.
    Pure function with no side effects.
    
    Args:
        user_ids_to_delete: List of user IDs to delete
        teams: List of (team_name, manager_id) tuples
        shifts: List of (username, user_id) tuples
        
    Returns:
        List of error messages (empty if safe to delete)
    """
    errors: list[str] = []
    
    # Check if any deleted users are team managers
    for team_name, manager_id in teams:
        if manager_id in user_ids_to_delete:
            errors.append(f"Cannot delete user: they manage team '{team_name}'")
    
    # Check if any deleted users have active shifts
    for username, user_id in shifts:
        if user_id in user_ids_to_delete:
            errors.append(f"Cannot delete user '{username}': they have active shifts")
            break  # Only report once
    
    return errors


def validate_date_format(date_str: str, field_name: str) -> list[str]:
    """
    Validate that a string is in ISO date format (YYYY-MM-DD).
    
    Args:
        date_str: Date string to validate
        field_name: Name of the field for error messages
        
    Returns:
        List of error messages (empty if valid)
    """
    from datetime import date as date_cls
    
    errors: list[str] = []
    try:
        date_cls.fromisoformat(date_str)
    except ValueError:
        errors.append(f"{field_name}: invalid date (use YYYY-MM-DD)")
    return errors


def validate_date_range(start: str, end: str, field_prefix: str = "") -> list[str]:
    """
    Validate that start date is before or equal to end date.
    
    Args:
        start: Start date string (YYYY-MM-DD)
        end: End date string (YYYY-MM-DD)
        field_prefix: Prefix for error messages (e.g., "Row 1")
        
    Returns:
        List of error messages (empty if valid)
    """
    errors: list[str] = []
    
    # First validate both dates are valid
    errors.extend(validate_date_format(start, f"{field_prefix} start".strip()))
    errors.extend(validate_date_format(end, f"{field_prefix} end".strip()))
    
    # Only check range if both dates are valid
    if not errors and start > end:
        prefix = f"{field_prefix}: " if field_prefix else ""
        errors.append(f"{prefix}start must be before or equal to end")
    
    return errors

