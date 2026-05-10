"""
Data models for QuickNav.
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional


@dataclass
class Tag:
    """Represents a tag that can be attached to directories."""

    name: str
    color: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        """Convert tag to dictionary for serialization."""
        return {
            "name": self.name,
            "color": self.color,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Tag":
        """Create a Tag from dictionary."""
        return cls(
            name=data["name"],
            color=data.get("color"),
            created_at=datetime.fromisoformat(data["created_at"])
            if "created_at" in data
            else datetime.now(),
        )


@dataclass
class Directory:
    """Represents a tracked directory with metadata."""

    path: str
    alias: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    visit_count: int = 0
    last_visited: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    project_type: Optional[str] = None
    description: Optional[str] = None

    @property
    def exists(self) -> bool:
        """Check if the directory still exists on disk."""
        return Path(self.path).exists()

    @property
    def name(self) -> str:
        """Get the directory name."""
        return Path(self.path).name

    def increment_visit(self) -> None:
        """Increment visit count and update last visited time."""
        self.visit_count += 1
        self.last_visited = datetime.now()

    def add_tag(self, tag: str) -> None:
        """Add a tag to the directory."""
        if tag not in self.tags:
            self.tags.append(tag)

    def remove_tag(self, tag: str) -> bool:
        """Remove a tag from the directory. Returns True if tag was removed."""
        if tag in self.tags:
            self.tags.remove(tag)
            return True
        return False

    def to_dict(self) -> dict:
        """Convert directory to dictionary for serialization."""
        return {
            "path": self.path,
            "alias": self.alias,
            "tags": self.tags,
            "visit_count": self.visit_count,
            "last_visited": self.last_visited.isoformat() if self.last_visited else None,
            "created_at": self.created_at.isoformat(),
            "project_type": self.project_type,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Directory":
        """Create a Directory from dictionary."""
        return cls(
            path=data["path"],
            alias=data.get("alias"),
            tags=data.get("tags", []),
            visit_count=data.get("visit_count", 0),
            last_visited=datetime.fromisoformat(data["last_visited"])
            if data.get("last_visited")
            else None,
            created_at=datetime.fromisoformat(data["created_at"])
            if "created_at" in data
            else datetime.now(),
            project_type=data.get("project_type"),
            description=data.get("description"),
        )


@dataclass
class SearchResult:
    """Represents a search result with score."""

    directory: Directory
    score: float
    match_type: str  # "exact", "alias", "tag", "fuzzy", "path"

    @property
    def relevance(self) -> float:
        """Calculate relevance score combining match score and visit count."""
        # Weight recent visits more heavily
        visit_weight = min(self.directory.visit_count * 0.1, 1.0)
        return self.score + visit_weight
