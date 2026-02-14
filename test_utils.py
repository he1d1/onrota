"""
Unit tests for validation functions in utils.py

Run with: python -m unittest test_utils -v
Or: python test_utils.py
"""

import unittest
from utils import (
    validate_required,
    validate_unique,
    validate_password_match,
    validate_date_format,
    validate_date_range,
    validate_length,
    validate_password_strength,
    validate_registration_form,
    validate_login_form,
    validate_user_row,
    validate_new_user,
    validate_team_row,
    validate_new_team,
    validate_shift_row,
    validate_new_shift,
    check_duplicate_values,
    validate_cascade_delete_users,
    validate_directory_path,
    USERNAME_MIN_LENGTH,
    USERNAME_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
)


class TestBasicValidation(unittest.TestCase):
    """Test basic validation functions."""
    
    def test_validate_required_with_value(self):
        """Test that validate_required passes with non-empty value."""
        errors = validate_required("username", "Username")
        self.assertEqual(errors, [])
    
    def test_validate_required_empty(self):
        """Test that validate_required fails with empty value."""
        errors = validate_required("", "Username")
        self.assertEqual(len(errors), 1)
        self.assertIn("Username is required", errors[0])
    
    def test_validate_required_whitespace(self):
        """Test that validate_required fails with whitespace only."""
        errors = validate_required("   ", "Username")
        self.assertEqual(len(errors), 1)
        self.assertIn("Username is required", errors[0])
    
    def test_validate_unique_passes(self):
        """Test that validate_unique passes when value is unique."""
        errors = validate_unique("newuser", ["user1", "user2"], "Username")
        self.assertEqual(errors, [])
    
    def test_validate_unique_fails(self):
        """Test that validate_unique fails when value exists."""
        errors = validate_unique("user1", ["user1", "user2"], "Username")
        self.assertEqual(len(errors), 1)
        self.assertIn("Username already exists", errors[0])
    
    def test_validate_password_match_passes(self):
        """Test that validate_password_match passes when passwords match."""
        errors = validate_password_match("password123", "password123")
        self.assertEqual(errors, [])
    
    def test_validate_password_match_fails(self):
        """Test that validate_password_match fails when passwords don't match."""
        errors = validate_password_match("password123", "different")
        self.assertEqual(len(errors), 1)
        self.assertIn("Passwords do not match", errors[0])


class TestDateValidation(unittest.TestCase):
    """Test date validation functions."""
    
    def test_validate_date_format_valid(self):
        """Test that validate_date_format passes with valid ISO date."""
        errors = validate_date_format("2024-01-15", "Start date")
        self.assertEqual(errors, [])
    
    def test_validate_date_format_invalid(self):
        """Test that validate_date_format fails with invalid date."""
        errors = validate_date_format("2024-13-45", "Start date")
        self.assertEqual(len(errors), 1)
        self.assertIn("invalid date", errors[0].lower())
    
    def test_validate_date_format_wrong_format(self):
        """Test that validate_date_format fails with wrong format."""
        errors = validate_date_format("01/15/2024", "Start date")
        self.assertEqual(len(errors), 1)
        self.assertIn("invalid date", errors[0].lower())
    
    def test_validate_date_range_valid(self):
        """Test that validate_date_range passes with valid range."""
        errors = validate_date_range("2024-01-01", "2024-01-31", "Shift")
        self.assertEqual(errors, [])
    
    def test_validate_date_range_same_date(self):
        """Test that validate_date_range passes when start equals end."""
        errors = validate_date_range("2024-01-15", "2024-01-15", "Shift")
        self.assertEqual(errors, [])
    
    def test_validate_date_range_invalid_order(self):
        """Test that validate_date_range fails when start is after end."""
        errors = validate_date_range("2024-12-31", "2024-01-01", "Shift")
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("before" in e.lower() for e in errors))
    
    def test_validate_date_range_invalid_dates(self):
        """Test that validate_date_range fails with invalid dates."""
        errors = validate_date_range("invalid", "2024-01-01", "Shift")
        self.assertGreater(len(errors), 0)


class TestLengthValidation(unittest.TestCase):
    """Test length validation functions."""
    
    def test_validate_length_valid(self):
        """Test that validate_length passes with valid length."""
        errors = validate_length("username", "Username", 2, 50)
        self.assertEqual(errors, [])
    
    def test_validate_length_too_short(self):
        """Test that validate_length fails when too short."""
        errors = validate_length("a", "Username", 2, 50)
        self.assertEqual(len(errors), 1)
        self.assertIn("at least 2 characters", errors[0])
    
    def test_validate_length_too_long(self):
        """Test that validate_length fails when too long."""
        errors = validate_length("a" * 51, "Username", 2, 50)
        self.assertEqual(len(errors), 1)
        self.assertIn("at most 50 characters", errors[0])
    
    def test_validate_length_strips_whitespace(self):
        """Test that validate_length strips whitespace before checking."""
        errors = validate_length("  ab  ", "Username", 2, 50)
        self.assertEqual(errors, [])


class TestPasswordStrength(unittest.TestCase):
    """Test password strength validation."""
    
    def test_validate_password_strength_valid(self):
        """Test that validate_password_strength passes with strong password."""
        errors = validate_password_strength("password123")
        self.assertEqual(errors, [])
    
    def test_validate_password_strength_too_short(self):
        """Test that validate_password_strength fails when too short."""
        errors = validate_password_strength("abc1")
        self.assertEqual(len(errors), 1)
        self.assertIn(f"at least {PASSWORD_MIN_LENGTH} characters", errors[0])
    
    def test_validate_password_strength_no_letter(self):
        """Test that validate_password_strength fails without letter."""
        errors = validate_password_strength("123456")
        self.assertEqual(len(errors), 1)
        self.assertIn("at least one letter", errors[0])
    
    def test_validate_password_strength_no_number(self):
        """Test that validate_password_strength fails without number."""
        errors = validate_password_strength("abcdef")
        self.assertEqual(len(errors), 1)
        self.assertIn("at least one number", errors[0])
    
    def test_validate_password_strength_multiple_issues(self):
        """Test that validate_password_strength reports multiple issues."""
        errors = validate_password_strength("abc")
        self.assertGreaterEqual(len(errors), 2)  # Too short AND no number


class TestFormValidation(unittest.TestCase):
    """Test composite form validation functions."""
    
    def test_validate_registration_form_valid(self):
        """Test that validate_registration_form passes with valid data."""
        errors = validate_registration_form(
            "newuser",
            "password123",
            "password123",
            ["user1", "user2"]
        )
        self.assertEqual(errors, [])
    
    def test_validate_registration_form_duplicate_username(self):
        """Test that validate_registration_form fails with duplicate username."""
        errors = validate_registration_form(
            "user1",
            "password123",
            "password123",
            ["user1", "user2"]
        )
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("already exists" in e.lower() for e in errors))
    
    def test_validate_registration_form_password_mismatch(self):
        """Test that validate_registration_form fails with password mismatch."""
        errors = validate_registration_form(
            "newuser",
            "password123",
            "different",
            []
        )
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("do not match" in e.lower() for e in errors))
    
    def test_validate_registration_form_weak_password(self):
        """Test that validate_registration_form fails with weak password."""
        errors = validate_registration_form(
            "newuser",
            "abc",
            "abc",
            []
        )
        self.assertGreater(len(errors), 0)
    
    def test_validate_login_form_valid(self):
        """Test that validate_login_form passes with valid data."""
        errors = validate_login_form("username", "password")
        self.assertEqual(errors, [])
    
    def test_validate_login_form_empty_username(self):
        """Test that validate_login_form fails with empty username."""
        errors = validate_login_form("", "password")
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("username" in e.lower() for e in errors))
    
    def test_validate_login_form_empty_password(self):
        """Test that validate_login_form fails with empty password."""
        errors = validate_login_form("username", "")
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("password" in e.lower() for e in errors))


class TestUserValidation(unittest.TestCase):
    """Test user-specific validation functions."""
    
    def test_validate_user_row_valid(self):
        """Test that validate_user_row passes with valid data."""
        errors = validate_user_row("username", "password", 1)
        self.assertEqual(errors, [])
    
    def test_validate_user_row_empty_username(self):
        """Test that validate_user_row fails with empty username."""
        errors = validate_user_row("", "password", 1)
        self.assertEqual(len(errors), 1)
        self.assertIn("Row 1", errors[0])
        self.assertIn("username", errors[0])
    
    def test_validate_user_row_empty_password(self):
        """Test that validate_user_row fails with empty password."""
        errors = validate_user_row("username", "", 1)
        self.assertEqual(len(errors), 1)
        self.assertIn("Row 1", errors[0])
        self.assertIn("password", errors[0])
    
    def test_validate_new_user_valid(self):
        """Test that validate_new_user passes with valid data."""
        errors = validate_new_user("newuser", "password", ["user1"])
        self.assertEqual(errors, [])
    
    def test_validate_new_user_duplicate(self):
        """Test that validate_new_user fails with duplicate username."""
        errors = validate_new_user("user1", "password", ["user1"])
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("already taken" in e.lower() for e in errors))


class TestTeamValidation(unittest.TestCase):
    """Test team-specific validation functions."""
    
    def test_validate_team_row_valid(self):
        """Test that validate_team_row passes with valid data."""
        errors = validate_team_row("Team A", "manager1", 1)
        self.assertEqual(errors, [])
    
    def test_validate_team_row_empty_name(self):
        """Test that validate_team_row fails with empty name."""
        errors = validate_team_row("", "manager1", 1)
        self.assertEqual(len(errors), 1)
        self.assertIn("Row 1", errors[0])
        self.assertIn("name", errors[0])
    
    def test_validate_team_row_empty_manager(self):
        """Test that validate_team_row fails with empty manager."""
        errors = validate_team_row("Team A", "", 1)
        self.assertEqual(len(errors), 1)
        self.assertIn("Row 1", errors[0])
        self.assertIn("manager", errors[0])
    
    def test_validate_new_team_valid(self):
        """Test that validate_new_team passes with valid data."""
        errors = validate_new_team("New Team", "manager1", ["Team A"])
        self.assertEqual(errors, [])
    
    def test_validate_new_team_duplicate(self):
        """Test that validate_new_team fails with duplicate name."""
        errors = validate_new_team("Team A", "manager1", ["Team A"])
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("already taken" in e.lower() for e in errors))


class TestShiftValidation(unittest.TestCase):
    """Test shift-specific validation functions."""
    
    def test_validate_shift_row_valid(self):
        """Test that validate_shift_row passes with valid data."""
        errors = validate_shift_row("user1", "2024-01-01", "2024-01-31", 1)
        self.assertEqual(errors, [])
    
    def test_validate_shift_row_empty_user(self):
        """Test that validate_shift_row fails with empty user."""
        errors = validate_shift_row("", "2024-01-01", "2024-01-31", 1)
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("user" in e.lower() for e in errors))
    
    def test_validate_shift_row_invalid_dates(self):
        """Test that validate_shift_row fails with invalid dates."""
        errors = validate_shift_row("user1", "2024-12-31", "2024-01-01", 1)
        self.assertGreater(len(errors), 0)
    
    def test_validate_new_shift_valid(self):
        """Test that validate_new_shift passes with valid data."""
        errors = validate_new_shift("user1", "2024-01-01", "2024-01-31")
        self.assertEqual(errors, [])
    
    def test_validate_new_shift_empty_fields(self):
        """Test that validate_new_shift fails with empty fields."""
        errors = validate_new_shift("", "", "")
        self.assertGreaterEqual(len(errors), 3)  # user, start, end all required


class TestUtilityValidation(unittest.TestCase):
    """Test utility validation functions."""
    
    def test_check_duplicate_values_no_duplicates(self):
        """Test that check_duplicate_values passes with unique values."""
        errors = check_duplicate_values(["a", "b", "c"], "username")
        self.assertEqual(errors, [])
    
    def test_check_duplicate_values_with_duplicates(self):
        """Test that check_duplicate_values fails with duplicates."""
        errors = check_duplicate_values(["a", "b", "a"], "username")
        self.assertEqual(len(errors), 1)
        self.assertIn("Duplicate username: a", errors[0])
    
    def test_check_duplicate_values_multiple_duplicates(self):
        """Test that check_duplicate_values reports all duplicates."""
        errors = check_duplicate_values(["a", "b", "a", "b"], "username")
        self.assertEqual(len(errors), 2)
    
    def test_validate_cascade_delete_users_safe(self):
        """Test that validate_cascade_delete_users passes when safe."""
        errors = validate_cascade_delete_users(
            ["user1"],
            [("Team A", "manager1")],
            [("user2", "user2")]
        )
        self.assertEqual(errors, [])
    
    def test_validate_cascade_delete_users_team_manager(self):
        """Test that validate_cascade_delete_users fails for team manager."""
        errors = validate_cascade_delete_users(
            ["manager1"],
            [("Team A", "manager1")],
            []
        )
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("manage team" in e.lower() for e in errors))
    
    def test_validate_cascade_delete_users_active_shifts(self):
        """Test that validate_cascade_delete_users fails for user with shifts."""
        errors = validate_cascade_delete_users(
            ["user1"],
            [],
            [("user1", "user1")]
        )
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("active shifts" in e.lower() for e in errors))
    
    def test_validate_directory_path_valid(self):
        """Test that validate_directory_path passes with valid directory."""
        result = validate_directory_path(".")
        self.assertTrue(result)
    
    def test_validate_directory_path_invalid(self):
        """Test that validate_directory_path fails with invalid path."""
        result = validate_directory_path("/nonexistent/path/12345")
        self.assertFalse(result)
    
    def test_validate_directory_path_empty(self):
        """Test that validate_directory_path fails with empty path."""
        result = validate_directory_path("")
        self.assertFalse(result)


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and boundary conditions."""
    
    def test_validate_length_exact_min(self):
        """Test validate_length with exact minimum length."""
        errors = validate_length("ab", "Username", 2, 50)
        self.assertEqual(errors, [])
    
    def test_validate_length_exact_max(self):
        """Test validate_length with exact maximum length."""
        errors = validate_length("a" * 50, "Username", 2, 50)
        self.assertEqual(errors, [])
    
    def test_validate_password_strength_exact_min(self):
        """Test validate_password_strength with exact minimum length."""
        password = "a" * (PASSWORD_MIN_LENGTH - 1) + "1"
        errors = validate_password_strength(password)
        self.assertEqual(errors, [])
    
    def test_validate_date_range_leap_year(self):
        """Test validate_date_range with leap year date."""
        errors = validate_date_range("2024-02-29", "2024-03-01", "Shift")
        self.assertEqual(errors, [])
    
    def test_validate_unique_case_sensitive(self):
        """Test that validate_unique is case-sensitive."""
        errors = validate_unique("User1", ["user1"], "Username")
        self.assertEqual(errors, [])  # Should pass as case-sensitive
    
    def test_check_duplicate_values_empty_list(self):
        """Test check_duplicate_values with empty list."""
        errors = check_duplicate_values([], "username")
        self.assertEqual(errors, [])
    
    def test_validate_cascade_delete_empty_lists(self):
        """Test validate_cascade_delete_users with empty lists."""
        errors = validate_cascade_delete_users([], [], [])
        self.assertEqual(errors, [])


def run_tests():
    """Run all tests with verbose output."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(__import__(__name__))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()


if __name__ == "__main__":
    import sys
    success = run_tests()
    sys.exit(0 if success else 1)

