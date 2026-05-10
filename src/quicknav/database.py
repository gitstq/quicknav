"""
Database management for QuickNav.

Handles storage and retrieval of directories and tags using JSON files.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from quicknav.models import Directory, Tag


class Database:
    """Manages persistent storage of directories and tags."""

    def __init__(self, db_path: Optional[Path] = None):
        """
        Initialize the database.

        Args:
            db_path: Path to the database file. Defaults to ~/.quicknav/db.json
        """
        if db_path is None:
            self.db_path = Path.home() / ".quicknav" / "db.json"
        else:
            self.db_path = Path(db_path)

        self._ensure_db_exists()
        self._data: Dict = self._load()

    def _ensure_db_exists(self) -> None:
        """Create database file and directory if they don't exist."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.db_path.exists():
            self._save({"directories": {}, "tags": {}, "version": "1.0.0"})

    def _load(self) -> Dict:
        """Load database from file."""
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {"directories": {}, "tags": {}, "version": "1.0.0"}

    def _save(self, data: Dict) -> None:
        """Save database to file."""
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    # Directory operations
    def add_directory(
        self,
        path: str,
        alias: Optional[str] = None,
        tags: Optional[List[str]] = None,
        description: Optional[str] = None,
    ) -> Directory:
        """
        Add a new directory to the database.

        Args:
            path: The directory path
            alias: Optional alias for quick access
            tags: Optional list of tags
            description: Optional description

        Returns:
            The created Directory object
        """
        # Normalize path
        path = str(Path(path).resolve())

        # Detect project type
        project_type = self._detect_project_type(path)

        directory = Directory(
            path=path,
            alias=alias,
            tags=tags or [],
            description=description,
            project_type=project_type,
            created_at=datetime.now(),
        )

        self._data["directories"][path] = directory.to_dict()
        self._save(self._data)
        return directory

    def get_directory(self, path: str) -> Optional[Directory]:
        """Get a directory by path."""
        path = str(Path(path).resolve())
        data = self._data["directories"].get(path)
        if data:
            return Directory.from_dict(data)
        return None

    def get_directory_by_alias(self, alias: str) -> Optional[Directory]:
        """Get a directory by its alias."""
        for dir_data in self._data["directories"].values():
            if dir_data.get("alias") == alias:
                return Directory.from_dict(dir_data)
        return None

    def update_directory(self, directory: Directory) -> None:
        """Update an existing directory."""
        self._data["directories"][directory.path] = directory.to_dict()
        self._save(self._data)

    def remove_directory(self, path: str) -> bool:
        """Remove a directory from the database."""
        path = str(Path(path).resolve())
        if path in self._data["directories"]:
            del self._data["directories"][path]
            self._save(self._data)
            return True
        return False

    def list_directories(
        self,
        tag: Optional[str] = None,
        project_type: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Directory]:
        """
        List all directories, optionally filtered.

        Args:
            tag: Filter by tag
            project_type: Filter by project type
            limit: Maximum number of results

        Returns:
            List of Directory objects
        """
        directories = []
        for dir_data in self._data["directories"].values():
            directory = Directory.from_dict(dir_data)

            # Apply filters
            if tag and tag not in directory.tags:
                continue
            if project_type and directory.project_type != project_type:
                continue

            directories.append(directory)

        # Sort by visit count (descending)
        directories.sort(key=lambda d: d.visit_count, reverse=True)

        if limit:
            directories = directories[:limit]

        return directories

    def record_visit(self, path: str) -> None:
        """Record a visit to a directory."""
        directory = self.get_directory(path)
        if directory:
            directory.increment_visit()
            self.update_directory(directory)

    # Tag operations
    def add_tag(self, name: str, color: Optional[str] = None) -> Tag:
        """Add a new tag."""
        tag = Tag(name=name, color=color)
        self._data["tags"][name] = tag.to_dict()
        self._save(self._data)
        return tag

    def get_tag(self, name: str) -> Optional[Tag]:
        """Get a tag by name."""
        data = self._data["tags"].get(name)
        if data:
            return Tag.from_dict(data)
        return None

    def remove_tag(self, name: str) -> bool:
        """Remove a tag."""
        if name in self._data["tags"]:
            del self._data["tags"][name]
            # Remove tag from all directories
            for dir_data in self._data["directories"].values():
                if name in dir_data.get("tags", []):
                    dir_data["tags"].remove(name)
            self._save(self._data)
            return True
        return False

    def list_tags(self) -> List[Tag]:
        """List all tags."""
        return [Tag.from_dict(data) for data in self._data["tags"].values()]

    def get_directories_by_tag(self, tag: str) -> List[Directory]:
        """Get all directories with a specific tag."""
        return self.list_directories(tag=tag)

    # Statistics
    def get_stats(self) -> Dict:
        """Get usage statistics."""
        directories = self.list_directories()
        total_visits = sum(d.visit_count for d in directories)

        # Most visited
        most_visited = sorted(directories, key=lambda d: d.visit_count, reverse=True)[:5]

        # Recently visited
        recently_visited = sorted(
            [d for d in directories if d.last_visited],
            key=lambda d: d.last_visited,
            reverse=True,
        )[:5]

        # Project types distribution
        project_types: Dict[str, int] = {}
        for d in directories:
            if d.project_type:
                project_types[d.project_type] = project_types.get(d.project_type, 0) + 1

        # Tags distribution
        tags_count: Dict[str, int] = {}
        for d in directories:
            for tag in d.tags:
                tags_count[tag] = tags_count.get(tag, 0) + 1

        return {
            "total_directories": len(directories),
            "total_tags": len(self._data["tags"]),
            "total_visits": total_visits,
            "most_visited": [{"path": d.path, "visits": d.visit_count} for d in most_visited],
            "recently_visited": [
                {"path": d.path, "last_visited": d.last_visited.isoformat() if d.last_visited else None}
                for d in recently_visited
            ],
            "project_types": project_types,
            "tags_distribution": tags_count,
        }

    # Import/Export
    def export_config(self, output_path: Path) -> None:
        """Export configuration to a file."""
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)

    def import_config(self, input_path: Path, merge: bool = True) -> None:
        """
        Import configuration from a file.

        Args:
            input_path: Path to the config file
            merge: If True, merge with existing data. If False, replace.
        """
        with open(input_path, "r", encoding="utf-8") as f:
            imported = json.load(f)

        if merge:
            # Merge directories (imported overwrites existing with same path)
            self._data["directories"].update(imported.get("directories", {}))
            self._data["tags"].update(imported.get("tags", {}))
        else:
            self._data = imported

        self._save(self._data)

    # Cleanup
    def cleanup_missing(self) -> int:
        """Remove directories that no longer exist on disk. Returns count removed."""
        removed = 0
        to_remove = []

        for path in self._data["directories"]:
            if not Path(path).exists():
                to_remove.append(path)

        for path in to_remove:
            del self._data["directories"][path]
            removed += 1

        if removed > 0:
            self._save(self._data)

        return removed

    @staticmethod
    def _detect_project_type(path: str) -> Optional[str]:
        """Detect the project type based on files in the directory."""
        dir_path = Path(path)

        # Check for various project indicators
        indicators = {
            "python": ["pyproject.toml", "setup.py", "requirements.txt", "Pipfile", "poetry.lock"],
            "node": ["package.json", "yarn.lock", "pnpm-lock.yaml"],
            "rust": ["Cargo.toml", "Cargo.lock"],
            "go": ["go.mod", "go.sum"],
            "java": ["pom.xml", "build.gradle", "build.gradle.kts"],
            "ruby": ["Gemfile", "Gemfile.lock"],
            "php": ["composer.json", "composer.lock"],
            "dotnet": ["*.csproj", "*.fsproj", "*.vbproj"],
            "flutter": ["pubspec.yaml"],
            "git": [".git"],
            "docker": ["Dockerfile", "docker-compose.yml", "docker-compose.yaml"],
        }

        for project_type, files in indicators.items():
            for pattern in files:
                if pattern.startswith("*"):
                    # Glob pattern
                    if list(dir_path.glob(pattern)):
                        return project_type
                else:
                    if (dir_path / pattern).exists():
                        return project_type

        return None
