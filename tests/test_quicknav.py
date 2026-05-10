"""
Unit tests for QuickNav.
"""

import json
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from quicknav.database import Database
from quicknav.models import Directory, Tag
from quicknav.search import SearchEngine


@pytest.fixture
def temp_db_path(tmp_path):
    """Create a temporary database path."""
    return tmp_path / "test_db.json"


@pytest.fixture
def db(temp_db_path):
    """Create a test database."""
    return Database(db_path=temp_db_path)


@pytest.fixture
def temp_directories(tmp_path):
    """Create temporary directories for testing."""
    dirs = {
        "project1": tmp_path / "project1",
        "project2": tmp_path / "project2",
        "docs": tmp_path / "docs",
    }
    for d in dirs.values():
        d.mkdir()
    return dirs


class TestModels:
    """Tests for data models."""

    def test_tag_creation(self):
        """Test Tag model creation."""
        tag = Tag(name="work", color="blue")
        assert tag.name == "work"
        assert tag.color == "blue"
        assert isinstance(tag.created_at, datetime)

    def test_tag_serialization(self):
        """Test Tag serialization to/from dict."""
        tag = Tag(name="work", color="blue")
        data = tag.to_dict()
        restored = Tag.from_dict(data)
        assert restored.name == tag.name
        assert restored.color == tag.color

    def test_directory_creation(self):
        """Test Directory model creation."""
        directory = Directory(
            path="/home/user/projects",
            alias="proj",
            tags=["work", "python"],
            visit_count=5,
        )
        assert directory.path == "/home/user/projects"
        assert directory.alias == "proj"
        assert directory.tags == ["work", "python"]
        assert directory.visit_count == 5

    def test_directory_increment_visit(self):
        """Test Directory visit increment."""
        directory = Directory(path="/test")
        assert directory.visit_count == 0
        directory.increment_visit()
        assert directory.visit_count == 1
        assert directory.last_visited is not None

    def test_directory_add_remove_tag(self):
        """Test Directory tag operations."""
        directory = Directory(path="/test")
        directory.add_tag("work")
        assert "work" in directory.tags
        directory.add_tag("work")  # Should not duplicate
        assert len(directory.tags) == 1
        assert directory.remove_tag("work")
        assert "work" not in directory.tags
        assert not directory.remove_tag("nonexistent")


class TestDatabase:
    """Tests for database operations."""

    def test_add_directory(self, db, temp_directories):
        """Test adding a directory."""
        path = str(temp_directories["project1"])
        directory = db.add_directory(path, alias="proj1", tags=["work"])

        assert directory.path == path
        assert directory.alias == "proj1"
        assert "work" in directory.tags

        # Verify it's saved
        retrieved = db.get_directory(path)
        assert retrieved is not None
        assert retrieved.alias == "proj1"

    def test_get_directory_by_alias(self, db, temp_directories):
        """Test retrieving a directory by alias."""
        path = str(temp_directories["project1"])
        db.add_directory(path, alias="myproject")

        directory = db.get_directory_by_alias("myproject")
        assert directory is not None
        assert directory.path == path

    def test_remove_directory(self, db, temp_directories):
        """Test removing a directory."""
        path = str(temp_directories["project1"])
        db.add_directory(path)

        assert db.remove_directory(path)
        assert db.get_directory(path) is None

    def test_list_directories(self, db, temp_directories):
        """Test listing directories."""
        db.add_directory(str(temp_directories["project1"]), tags=["work"])
        db.add_directory(str(temp_directories["project2"]), tags=["personal"])
        db.add_directory(str(temp_directories["docs"]), tags=["work"])

        all_dirs = db.list_directories()
        assert len(all_dirs) == 3

        work_dirs = db.list_directories(tag="work")
        assert len(work_dirs) == 2

    def test_record_visit(self, db, temp_directories):
        """Test recording visits."""
        path = str(temp_directories["project1"])
        db.add_directory(path)

        db.record_visit(path)
        directory = db.get_directory(path)
        assert directory.visit_count == 1
        assert directory.last_visited is not None

    def test_tag_operations(self, db):
        """Test tag CRUD operations."""
        tag = db.add_tag("work", color="blue")
        assert tag.name == "work"

        retrieved = db.get_tag("work")
        assert retrieved is not None
        assert retrieved.color == "blue"

        assert db.remove_tag("work")
        assert db.get_tag("work") is None

    def test_export_import(self, db, temp_directories, tmp_path):
        """Test export and import functionality."""
        db.add_directory(str(temp_directories["project1"]), alias="proj1")
        db.add_tag("work")

        export_path = tmp_path / "export.json"
        db.export_config(export_path)

        # Create new database and import
        new_db_path = tmp_path / "new_db.json"
        new_db = Database(db_path=new_db_path)
        new_db.import_config(export_path)

        assert len(new_db.list_directories()) == 1
        assert new_db.get_tag("work") is not None

    def test_cleanup_missing(self, db, temp_directories, tmp_path):
        """Test cleanup of missing directories."""
        db.add_directory(str(temp_directories["project1"]))

        # Add a non-existent directory
        fake_path = str(tmp_path / "nonexistent")
        db.add_directory(fake_path)

        removed = db.cleanup_missing()
        assert removed == 1
        assert db.get_directory(fake_path) is None

    def test_project_type_detection(self, db, tmp_path):
        """Test automatic project type detection."""
        # Create a Python project
        py_proj = tmp_path / "pyproject"
        py_proj.mkdir()
        (py_proj / "pyproject.toml").touch()

        directory = db.add_directory(str(py_proj))
        assert directory.project_type == "python"

        # Create a Node project
        node_proj = tmp_path / "nodeproject"
        node_proj.mkdir()
        (node_proj / "package.json").touch()

        directory = db.add_directory(str(node_proj))
        assert directory.project_type == "node"


class TestSearch:
    """Tests for search functionality."""

    @pytest.fixture
    def search_engine(self, db, temp_directories):
        """Create a search engine with test data."""
        db.add_directory(str(temp_directories["project1"]), alias="proj1", tags=["work", "python"])
        db.add_directory(str(temp_directories["project2"]), alias="proj2", tags=["personal"])
        db.add_directory(str(temp_directories["docs"]), alias="documentation", tags=["work"])
        return SearchEngine(db)

    def test_search_by_alias(self, search_engine):
        """Test searching by alias."""
        results = search_engine.search("proj1")
        assert len(results) >= 1
        assert results[0].directory.alias == "proj1"
        assert results[0].match_type == "alias"

    def test_search_by_tag(self, search_engine):
        """Test searching by tag."""
        results = search_engine.search_by_tag("work")
        assert len(results) == 2

    def test_fuzzy_search(self, search_engine):
        """Test fuzzy search."""
        results = search_engine.fuzzy_search("proj")
        assert len(results) >= 2

    def test_search_empty_query(self, search_engine):
        """Test search with empty query returns frequent directories."""
        results = search_engine.search("")
        assert len(results) > 0

    def test_get_suggestions(self, search_engine):
        """Test autocomplete suggestions."""
        suggestions = search_engine.get_suggestions("pro")
        assert len(suggestions) > 0

    def test_get_recent(self, db, temp_directories):
        """Test getting recent directories."""
        # Add directories and record visits
        path1 = str(temp_directories["project1"])
        path2 = str(temp_directories["project2"])

        db.add_directory(path1)
        db.add_directory(path2)
        db.record_visit(path1)
        db.record_visit(path2)

        search = SearchEngine(db)
        recent = search.get_recent()
        assert len(recent) == 2

    def test_get_frequent(self, db, temp_directories):
        """Test getting frequent directories."""
        path1 = str(temp_directories["project1"])
        path2 = str(temp_directories["project2"])

        db.add_directory(path1)
        db.add_directory(path2)

        # Visit path1 more times
        for _ in range(5):
            db.record_visit(path1)
        db.record_visit(path2)

        search = SearchEngine(db)
        frequent = search.get_frequent()
        assert frequent[0].directory.path == path1


class TestCLI:
    """Tests for CLI commands."""

    def test_version(self, runner):
        """Test version command."""
        from click.testing import CliRunner
        from quicknav.cli import main

        result = runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert "QuickNav" in result.output

    def test_help(self, runner):
        """Test help command."""
        from click.testing import CliRunner
        from quicknav.cli import main

        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "Smart directory navigation" in result.output


# Additional fixture for CLI tests
@pytest.fixture
def runner():
    """Create a CLI test runner."""
    from click.testing import CliRunner
    return CliRunner()
