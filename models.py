"""
Data models for the Onrota application.
Handles serialization, deserialization, and storage of application data.
"""

from __future__ import annotations

from dataclasses import dataclass, fields as dataclass_fields
from typing import get_type_hints, Any, ClassVar, cast
from csv import DictReader, DictWriter
import os


@dataclass
class Model:
    """
    Base model class providing serialization, storage, and registry functionality.
    All domain models inherit from this class.
    """
    _registry: ClassVar[dict[str, type[Model]]] = {}
    _storage: ClassVar[dict[str, list[Model]]] = {}
    _dirname: ClassVar[str] 
    _filename: ClassVar[str]
    _type: ClassVar[str]

    def __init_subclass__(cls, type_key: str | None = None, **kwargs):
        """Register subclasses and set up their type identifiers."""
        super().__init_subclass__(**kwargs)
        cls._type = type_key or cls.__name__.lower()
        cls._registry[cls._type] = cls
        if not hasattr(cls, 'filename') or cls.filename is None:
            cls.filename = f"{cls.__name__.lower()}.csv"

    @classmethod
    def deserialize(cls, row: dict[str, str]) -> Model:
        """
        Deserialize a CSV row into a model instance with validation.
        
        Args:
            row: Dictionary containing field names and string values
            
        Returns:
            Model instance with typed fields
            
        Raises:
            ValueError: If required fields are missing or values are invalid
        """
        hints = get_type_hints(cls)
        kwargs: dict[str, Any] = {}
        for f in dataclass_fields(cls):
            if f.name not in row:
                raise ValueError(f"Missing field '{f.name}' for {cls.__name__}")
            
            value = row[f.name].strip()  # Strip whitespace
            
            # Validate non-empty for required string fields
            if hints[f.name] == str and not value and f.name not in ['team_id']:
                raise ValueError(f"Empty value for required field '{f.name}' on {cls.__name__}")
            
            typ = cast(type, hints[f.name])
            try:
                kwargs[f.name] = typ(value)
            except (ValueError, TypeError) as e:
                raise ValueError(f"Invalid value for '{f.name}' on {cls.__name__}: {row[f.name]!r}") from e
        
        # Perform model-specific validation
        instance = cls(**kwargs)
        instance.validate()
        return instance
    
    def validate(self) -> None:
        """
        Validate model data integrity. Override in subclasses for specific validation.
        
        Raises:
            ValueError: If data is invalid
        """
        pass  # Base implementation does nothing

    def serialize(self) -> dict[str, str]:
        """
        Serialize model instance to a dictionary for CSV storage.
        
        Returns:
            Dictionary with string values suitable for CSV writing
        """
        row = {f.name: str(getattr(self, f.name)) for f in dataclass_fields(self)}
        row["type"] = self._type
        return row

    @classmethod
    def save(cls) -> None:
        """
        Save all instances of this model and its siblings to CSV file.
        Siblings are models that share the same filename.
        
        Raises:
            IOError: If file cannot be written
            PermissionError: If insufficient permissions to write file
        """
        rows = [
            model.serialize()
            for sibling in cls.siblings()
            for model in sibling.get_all()
        ]

        path = os.path.join(Model._dirname, cls.filename)

        try:
            with open(path, "w", newline="") as f:
                if not rows:
                    f.truncate()
                    return
                writer = DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
        except (IOError, PermissionError) as e:
            raise IOError(f"Failed to save {cls.__name__} data to {path}: {e}") from e

    @classmethod
    def load_all(cls, dirname: str) -> None:
        """
        Load all models from CSV files in the specified directory.
        
        Args:
            dirname: Directory path containing CSV files
            
        Raises:
            ValueError: If path exists but is not a file, or if data is invalid
            IOError: If file cannot be read
            KeyError: If required 'type' field is missing from CSV
        """
        if not os.path.isdir(dirname):
            raise ValueError(f"Directory does not exist: {dirname}")
            
        cls._dirname = dirname

        # Dedupe filenames since siblings share them
        filenames = {model.filename for model in cls._registry.values()}

        for filename in filenames:
            path = os.path.join(dirname, filename)

            if not os.path.isfile(path):
                if os.path.exists(path):
                    raise ValueError(f"{path} exists but is not a file")
                continue

            try:
                with open(path) as f:
                    for row_num, row in enumerate(DictReader(f), start=2):  # start=2 accounts for header
                        try:
                            if "type" not in row:
                                raise KeyError(f"Missing 'type' field in {filename} at row {row_num}")
                            if row["type"] not in cls._registry:
                                raise ValueError(f"Unknown type '{row['type']}' in {filename} at row {row_num}")
                            model_cls = cls._registry[row["type"]]
                            model_cls.add(model_cls.deserialize(row))
                        except (ValueError, KeyError) as e:
                            raise ValueError(f"Error loading {filename} at row {row_num}: {e}") from e
            except IOError as e:
                raise IOError(f"Failed to read {path}: {e}") from e

    @classmethod
    def siblings(cls) -> list[type[Model]]:
        """
        Get all model classes that share the same CSV file.
        
        Returns:
            List of model classes with the same filename
        """
        return [model for model in cls._registry.values() if model.filename == cls.filename]

    @classmethod
    def get_all(cls) -> list[Model]:
        """
        Get all instances of this specific model type.
        
        Returns:
            List of model instances
        """
        return cls._storage.get(cls._type, [])

    @classmethod
    def get_all_siblings(cls) -> list[Model]:
        """
        Get all instances of this model and its siblings.
        
        Returns:
            List of all model instances sharing the same file
        """
        return [
            model
            for sibling in cls.siblings() 
            for model in sibling.get_all()
        ]

    @classmethod
    def add(cls, instance: Model) -> Model:
        """
        Add a model instance to storage.
        
        Args:
            instance: Model instance to add
            
        Returns:
            The added instance
        """
        cls._storage.setdefault(cls._type, []).append(instance)
        return instance


@dataclass
class User(Model):
    """Standard user with team membership."""
    id: str
    username: str
    password: str
    team_id: str
    
    def validate(self) -> None:
        """
        Validate user data integrity.
        
        Raises:
            ValueError: If data is invalid
        """
        # Validate ID format (should be UUID)
        if not self.id or len(self.id) < 10:
            raise ValueError(f"Invalid user ID: {self.id}")
        
        # Validate username
        if not self.username or len(self.username) < 2:
            raise ValueError(f"Username must be at least 2 characters: {self.username}")
        if len(self.username) > 50:
            raise ValueError(f"Username too long (max 50 characters): {self.username}")
        
        # Validate password (should be hashed - 64 chars for SHA-256)
        if not self.password:
            raise ValueError("Password cannot be empty")
        if len(self.password) > 100:
            raise ValueError(f"Password hash too long: {len(self.password)} characters")


@dataclass
class Manager(User):
    """Manager user who can manage teams."""
    pass


@dataclass
class Admin(User):
    """Administrator with full system access."""
    pass


@dataclass
class Team(Model):
    """Team with members and a manager."""
    id: str
    name: str
    manager_id: str

    def validate(self) -> None:
        """
        Validate team data integrity.
        
        Raises:
            ValueError: If data is invalid
        """
        if not self.id or len(self.id) < 10:
            raise ValueError(f"Invalid team ID: {self.id}")
        
        if not self.name or len(self.name) < 2:
            raise ValueError(f"Team name must be at least 2 characters: {self.name}")
        if len(self.name) > 100:
            raise ValueError(f"Team name too long (max 100 characters): {self.name}")
        
        if not self.manager_id:
            raise ValueError("Team must have a manager")

    def get_members(self) -> list[User]:
        """
        Get all users who are members of this team.
        
        Returns:
            List of User instances in this team
        """
        return [
            u for u in cast(list[User], User.get_all_siblings())
            if u.team_id == self.id
        ]


@dataclass
class Shift(Model):
    """Work shift assignment for a user."""
    id: str
    user_id: str
    start: str  # ISO format date (YYYY-MM-DD)
    end: str    # ISO format date (YYYY-MM-DD)
    
    def validate(self) -> None:
        """
        Validate shift data integrity.
        
        Raises:
            ValueError: If data is invalid
        """
        from datetime import date as date_cls, timedelta
        
        if not self.id or len(self.id) < 10:
            raise ValueError(f"Invalid shift ID: {self.id}")
        
        if not self.user_id:
            raise ValueError("Shift must have a user_id")
        
        # Validate date formats
        try:
            start_date = date_cls.fromisoformat(self.start)
        except ValueError as e:
            raise ValueError(f"Invalid start date format: {self.start}") from e
        
        try:
            end_date = date_cls.fromisoformat(self.end)
        except ValueError as e:
            raise ValueError(f"Invalid end date format: {self.end}") from e
        
        # Validate date range
        if start_date > end_date:
            raise ValueError(f"Start date {self.start} must be before or equal to end date {self.end}")
        
        # Validate reasonable shift duration (max 365 days)
        duration = (end_date - start_date).days
        if duration > 365:
            raise ValueError(f"Shift duration too long: {duration} days (max 365)")

