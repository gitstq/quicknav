"""
Search functionality for QuickNav.

Provides fuzzy search and various matching algorithms for finding directories.
"""

from pathlib import Path
from typing import List, Optional, Tuple

from rapidfuzz import fuzz, process

from quicknav.database import Database
from quicknav.models import Directory, SearchResult


class SearchEngine:
    """Handles directory search with multiple matching strategies."""

    def __init__(self, database: Database):
        """
        Initialize the search engine.

        Args:
            database: The database to search in
        """
        self.db = database

    def search(
        self,
        query: str,
        limit: int = 10,
        include_tags: bool = True,
        include_alias: bool = True,
    ) -> List[SearchResult]:
        """
        Search for directories matching the query.

        Args:
            query: The search query
            limit: Maximum number of results
            include_tags: Whether to include tag matches
            include_alias: Whether to include alias matches

        Returns:
            List of SearchResult objects sorted by relevance
        """
        results: List[SearchResult] = []
        directories = self.db.list_directories()

        if not query:
            # Return all directories sorted by visit count
            for d in directories[:limit]:
                results.append(SearchResult(directory=d, score=0.0, match_type="path"))
            return results

        query_lower = query.lower()

        for directory in directories:
            result = self._match_directory(
                directory, query, query_lower, include_tags, include_alias
            )
            if result:
                results.append(result)

        # Sort by relevance (score + visit weight)
        results.sort(key=lambda r: r.relevance, reverse=True)

        return results[:limit]

    def _match_directory(
        self,
        directory: Directory,
        query: str,
        query_lower: str,
        include_tags: bool,
        include_alias: bool,
    ) -> Optional[SearchResult]:
        """
        Try to match a directory against the query using various strategies.

        Returns SearchResult if matched, None otherwise.
        """
        # 1. Exact alias match (highest priority)
        if include_alias and directory.alias:
            if directory.alias.lower() == query_lower:
                return SearchResult(directory=directory, score=100.0, match_type="alias")

        # 2. Exact path match
        if directory.path.lower() == query_lower:
            return SearchResult(directory=directory, score=95.0, match_type="exact")

        # 3. Exact tag match
        if include_tags:
            for tag in directory.tags:
                if tag.lower() == query_lower:
                    return SearchResult(directory=directory, score=90.0, match_type="tag")

        # 4. Directory name contains query
        dir_name = directory.name.lower()
        if query_lower in dir_name:
            score = 80.0 + (len(query_lower) / len(dir_name) * 10)
            return SearchResult(directory=directory, score=score, match_type="path")

        # 5. Alias partial match
        if include_alias and directory.alias:
            if query_lower in directory.alias.lower():
                score = 75.0 + (len(query_lower) / len(directory.alias) * 10)
                return SearchResult(directory=directory, score=score, match_type="alias")

        # 6. Tag partial match
        if include_tags:
            for tag in directory.tags:
                if query_lower in tag.lower():
                    score = 70.0 + (len(query_lower) / len(tag) * 5)
                    return SearchResult(directory=directory, score=score, match_type="tag")

        # 7. Path contains query
        path_lower = directory.path.lower()
        if query_lower in path_lower:
            score = 60.0 + (len(query_lower) / len(path_lower) * 10)
            return SearchResult(directory=directory, score=score, match_type="path")

        # 8. Fuzzy match on directory name
        fuzzy_score = fuzz.partial_ratio(query_lower, dir_name)
        if fuzzy_score >= 70:
            return SearchResult(
                directory=directory, score=fuzzy_score * 0.6, match_type="fuzzy"
            )

        # 9. Fuzzy match on alias
        if include_alias and directory.alias:
            fuzzy_score = fuzz.partial_ratio(query_lower, directory.alias.lower())
            if fuzzy_score >= 70:
                return SearchResult(
                    directory=directory, score=fuzzy_score * 0.55, match_type="fuzzy"
                )

        return None

    def search_by_tag(self, tag: str, limit: int = 10) -> List[SearchResult]:
        """Search for directories by tag."""
        directories = self.db.get_directories_by_tag(tag)
        results = [
            SearchResult(directory=d, score=100.0, match_type="tag") for d in directories
        ]
        return results[:limit]

    def search_by_project_type(self, project_type: str, limit: int = 10) -> List[SearchResult]:
        """Search for directories by project type."""
        directories = self.db.list_directories(project_type=project_type)
        results = [
            SearchResult(directory=d, score=100.0, match_type="path") for d in directories
        ]
        return results[:limit]

    def fuzzy_search(self, query: str, limit: int = 10) -> List[SearchResult]:
        """
        Perform pure fuzzy search using rapidfuzz.

        This is more lenient than the regular search and will find
        matches even with typos.
        """
        directories = self.db.list_directories()

        # Create choices dictionary: path -> searchable text
        choices = {}
        for d in directories:
            # Combine name, alias, and tags for searching
            searchable = d.name
            if d.alias:
                searchable += f" {d.alias}"
            if d.tags:
                searchable += f" {' '.join(d.tags)}"
            choices[d.path] = searchable

        # Perform fuzzy search
        results = process.extract(
            query,
            choices,
            scorer=fuzz.WRatio,
            limit=limit,
        )

        search_results = []
        for path, score, _ in results:
            directory = self.db.get_directory(path)
            if directory and score >= 50:
                search_results.append(
                    SearchResult(directory=directory, score=score, match_type="fuzzy")
                )

        return search_results

    def get_suggestions(self, partial: str, limit: int = 5) -> List[str]:
        """
        Get autocomplete suggestions for a partial query.

        Returns a list of suggested completions.
        """
        suggestions = set()
        partial_lower = partial.lower()

        directories = self.db.list_directories()
        tags = self.db.list_tags()

        # Suggest aliases
        for d in directories:
            if d.alias and d.alias.lower().startswith(partial_lower):
                suggestions.add(d.alias)

        # Suggest tags
        for tag in tags:
            if tag.name.lower().startswith(partial_lower):
                suggestions.add(f"#{tag.name}")

        # Suggest directory names
        for d in directories:
            if d.name.lower().startswith(partial_lower):
                suggestions.add(d.name)

        return sorted(suggestions)[:limit]

    def find_similar(self, path: str, limit: int = 5) -> List[SearchResult]:
        """
        Find directories similar to the given path.

        Useful for "did you mean?" suggestions.
        """
        directory = self.db.get_directory(path)
        if not directory:
            return []

        # Search by directory name
        name = directory.name
        return self.search(name, limit=limit + 1)  # +1 to exclude self

    def get_recent(self, limit: int = 10) -> List[SearchResult]:
        """Get recently visited directories."""
        directories = self.db.list_directories()
        recent = sorted(
            [d for d in directories if d.last_visited],
            key=lambda d: d.last_visited,
            reverse=True,
        )[:limit]
        return [
            SearchResult(directory=d, score=100.0, match_type="path") for d in recent
        ]

    def get_frequent(self, limit: int = 10) -> List[SearchResult]:
        """Get most frequently visited directories."""
        directories = self.db.list_directories(limit=limit)
        return [
            SearchResult(directory=d, score=100.0, match_type="path") for d in directories
        ]
