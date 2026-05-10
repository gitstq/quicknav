"""
Command-line interface for QuickNav.

Provides the main CLI commands for directory navigation management.
"""

import os
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from quicknav import __version__
from quicknav.database import Database
from quicknav.search import SearchEngine

console = Console()


def get_db() -> Database:
    """Get database instance."""
    return Database()


def get_search_engine(db: Database) -> SearchEngine:
    """Get search engine instance."""
    return SearchEngine(db)


@click.group(invoke_without_command=True)
@click.option("--version", "-v", is_flag=True, help="Show version information")
@click.pass_context
def main(ctx: click.Context, version: bool) -> None:
    """
    🚀 QuickNav - Smart directory navigation with tags and fuzzy search.

    QuickNav helps you navigate directories faster by remembering your
    frequently used directories, allowing you to tag them, and providing
    fuzzy search capabilities.

    \b
    Quick Start:
        qn add /path/to/project --alias proj --tags work,python
        qn go proj
        qn search python
        qn list

    For shell integration, add this to your ~/.bashrc or ~/.zshrc:

        qn_cd() { cd "$(qn go "$1" --print)" 2>/dev/null || cd "$1"; }
        alias q='qn_cd'
    """
    if version:
        console.print(f"[bold green]QuickNav[/] version {__version__}")
        return

    if ctx.invoked_subcommand is None:
        # Show help when no subcommand is provided
        console.print(ctx.get_help())


@main.command()
@click.argument("path", type=click.Path(exists=True), default=".")
@click.option("--alias", "-a", help="Short alias for quick access")
@click.option("--tags", "-t", help="Comma-separated tags")
@click.option("--description", "-d", help="Description for this directory")
def add(path: str, alias: Optional[str], tags: Optional[str], description: Optional[str]) -> None:
    """
    Add a directory to QuickNav.

    \b
    Examples:
        qn add /home/user/projects
        qn add . --alias myproj --tags work,python
        qn add ~/Documents --description "My documents folder"
    """
    db = get_db()
    abs_path = str(Path(path).resolve())

    # Check if already exists
    existing = db.get_directory(abs_path)
    if existing:
        console.print(f"[yellow]Directory already tracked:[/] {abs_path}")
        if alias or tags or description:
            console.print("[dim]Updating with new values...[/]")
            if alias:
                existing.alias = alias
            if tags:
                existing.tags = tags.split(",")
            if description:
                existing.description = description
            db.update_directory(existing)
            console.print("[green]✓[/] Updated successfully")
        return

    # Add new directory
    tag_list = tags.split(",") if tags else None
    directory = db.add_directory(abs_path, alias=alias, tags=tag_list, description=description)

    console.print(f"[green]✓[/] Added directory: [bold]{directory.path}[/]")
    if directory.project_type:
        console.print(f"  [dim]Detected project type:[/] {directory.project_type}")
    if alias:
        console.print(f"  [dim]Alias:[/] {alias}")
    if tag_list:
        console.print(f"  [dim]Tags:[/] {', '.join(tag_list)}")


@main.command()
@click.argument("query", required=False)
@click.option("--print", "-p", "print_path", is_flag=True, help="Print path only (for scripting)")
@click.option("--fuzzy", "-f", is_flag=True, help="Use fuzzy matching")
@click.option("--tag", "-t", help="Search by tag")
def go(query: Optional[str], print_path: bool, fuzzy: bool, tag: Optional[str]) -> None:
    """
    Navigate to a directory (prints the path for cd integration).

    \b
    Examples:
        qn go proj          # Go to directory with alias 'proj'
        qn go python -t     # Go to directory tagged 'python'
        qn go myproj -f     # Fuzzy search for 'myproj'
        qn go --print proj  # Print path for shell integration
    """
    db = get_db()
    search = get_search_engine(db)

    results = []

    if tag:
        results = search.search_by_tag(tag, limit=1)
    elif query:
        if fuzzy:
            results = search.fuzzy_search(query, limit=1)
        else:
            results = search.search(query, limit=1)
    else:
        # No query, show most frequent
        results = search.get_frequent(limit=1)

    if not results:
        if print_path:
            console.print(".")  # Stay in current directory
        else:
            console.print("[yellow]No matching directory found[/]")
        return

    directory = results[0].directory

    # Record the visit
    db.record_visit(directory.path)

    if print_path:
        console.print(directory.path)
    else:
        console.print(f"[green]→[/] {directory.path}")
        if directory.description:
            console.print(f"  [dim]{directory.description}[/]")


@main.command("list")
@click.option("--tag", "-t", help="Filter by tag")
@click.option("--type", "-T", "project_type", help="Filter by project type")
@click.option("--limit", "-l", default=20, help="Maximum number of results")
@click.option("--all", "-a", "show_all", is_flag=True, help="Show all directories")
def list_dirs(tag: Optional[str], project_type: Optional[str], limit: int, show_all: bool) -> None:
    """
    List all tracked directories.

    \b
    Examples:
        qn list
        qn list --tag work
        qn list --type python
        qn list --all
    """
    db = get_db()
    directories = db.list_directories(tag=tag, project_type=project_type, limit=None if show_all else limit)

    if not directories:
        console.print("[yellow]No directories found[/]")
        return

    table = Table(title="Tracked Directories", show_header=True, header_style="bold cyan")
    table.add_column("Alias", style="green", width=12)
    table.add_column("Path", style="white")
    table.add_column("Tags", style="yellow", width=20)
    table.add_column("Type", style="magenta", width=10)
    table.add_column("Visits", justify="right", width=7)

    for d in directories:
        alias = d.alias or "-"
        tags_str = ", ".join(d.tags[:3]) if d.tags else "-"
        if len(d.tags) > 3:
            tags_str += "..."
        project = d.project_type or "-"
        table.add_row(alias, d.path, tags_str, project, str(d.visit_count))

    console.print(table)
    console.print(f"\n[dim]Total: {len(directories)} directories[/]")


@main.command()
@click.argument("query", required=False)
@click.option("--fuzzy", "-f", is_flag=True, help="Use fuzzy matching")
@click.option("--tag", "-t", help="Search by tag")
@click.option("--type", "-T", "project_type", help="Search by project type")
@click.option("--limit", "-l", default=10, help="Maximum number of results")
def search(
    query: Optional[str],
    fuzzy: bool,
    tag: Optional[str],
    project_type: Optional[str],
    limit: int,
) -> None:
    """
    Search for directories.

    \b
    Examples:
        qn search python
        qn search proj -f        # Fuzzy search
        qn search -t work        # Search by tag
        qn search -T node        # Search by project type
    """
    db = get_db()
    engine = get_search_engine(db)

    results = []

    if tag:
        results = engine.search_by_tag(tag, limit=limit)
    elif project_type:
        results = engine.search_by_project_type(project_type, limit=limit)
    elif query:
        if fuzzy:
            results = engine.fuzzy_search(query, limit=limit)
        else:
            results = engine.search(query, limit=limit)
    else:
        results = engine.get_frequent(limit=limit)

    if not results:
        console.print("[yellow]No results found[/]")
        return

    table = Table(title="Search Results", show_header=True, header_style="bold cyan")
    table.add_column("#", width=3)
    table.add_column("Path", style="white")
    table.add_column("Match", style="green", width=8)
    table.add_column("Score", justify="right", width=6)
    table.add_column("Visits", justify="right", width=6)

    for i, result in enumerate(results, 1):
        d = result.directory
        match_type = result.match_type
        score = f"{result.score:.0f}"
        table.add_row(str(i), d.path, match_type, score, str(d.visit_count))

    console.print(table)


@main.command()
@click.argument("path", type=click.Path(exists=True), required=False)
@click.option("--alias", "-a", help="Set or update alias")
@click.option("--add-tags", help="Add tags (comma-separated)")
@click.option("--remove-tags", help="Remove tags (comma-separated)")
@click.option("--description", "-d", help="Set description")
def edit(
    path: Optional[str],
    alias: Optional[str],
    add_tags: Optional[str],
    remove_tags: Optional[str],
    description: Optional[str],
) -> None:
    """
    Edit a tracked directory.

    \b
    Examples:
        qn edit /path/to/dir --alias newname
        qn edit . --add-tags work,important
        qn edit proj --remove-tags old
    """
    db = get_db()

    # Resolve path
    if path:
        abs_path = str(Path(path).resolve())
    else:
        abs_path = str(Path.cwd())

    directory = db.get_directory(abs_path)
    if not directory:
        # Try to find by alias
        directory = db.get_directory_by_alias(path) if path else None
        if not directory:
            console.print(f"[red]Directory not found:[/] {abs_path}")
            return

    # Apply changes
    changed = False
    if alias is not None:
        directory.alias = alias if alias else None
        changed = True
    if add_tags:
        for tag in add_tags.split(","):
            directory.add_tag(tag.strip())
        changed = True
    if remove_tags:
        for tag in remove_tags.split(","):
            directory.remove_tag(tag.strip())
        changed = True
    if description is not None:
        directory.description = description if description else None
        changed = True

    if changed:
        db.update_directory(directory)
        console.print(f"[green]✓[/] Updated: {directory.path}")
    else:
        console.print("[yellow]No changes made[/]")


@main.command()
@click.argument("path", required=False)
@click.confirmation_option(prompt="Are you sure you want to remove this directory?")
def remove(path: Optional[str]) -> None:
    """
    Remove a directory from QuickNav.

    \b
    Examples:
        qn remove /path/to/dir
        qn remove proj    # Remove by alias
    """
    db = get_db()

    if path:
        abs_path = str(Path(path).resolve())
    else:
        abs_path = str(Path.cwd())

    # Try to find by path first, then by alias
    directory = db.get_directory(abs_path)
    if not directory:
        directory = db.get_directory_by_alias(path) if path else None

    if not directory:
        console.print(f"[red]Directory not found:[/] {path or abs_path}")
        return

    if db.remove_directory(directory.path):
        console.print(f"[green]✓[/] Removed: {directory.path}")
    else:
        console.print(f"[red]Failed to remove:[/] {directory.path}")


@main.command()
@click.argument("name")
@click.option("--color", "-c", help="Tag color (hex or name)")
def tag(name: str, color: Optional[str]) -> None:
    """
    Create a new tag.

    \b
    Examples:
        qn tag work
        qn tag important --color red
    """
    db = get_db()

    existing = db.get_tag(name)
    if existing:
        console.print(f"[yellow]Tag already exists:[/] {name}")
        return

    db.add_tag(name, color=color)
    console.print(f"[green]✓[/] Created tag: {name}")


@main.command("tags")
def list_tags() -> None:
    """List all tags."""
    db = get_db()
    tags = db.list_tags()

    if not tags:
        console.print("[yellow]No tags found[/]")
        return

    table = Table(title="Tags", show_header=True, header_style="bold cyan")
    table.add_column("Name", style="green")
    table.add_column("Color", style="white")
    table.add_column("Directories", justify="right")

    for tag in tags:
        dirs = db.get_directories_by_tag(tag.name)
        table.add_row(tag.name, tag.color or "-", str(len(dirs)))

    console.print(table)


@main.command()
@click.argument("name")
@click.confirmation_option(prompt="Are you sure you want to delete this tag?")
def rmtag(name: str) -> None:
    """Remove a tag."""
    db = get_db()

    if db.remove_tag(name):
        console.print(f"[green]✓[/] Removed tag: {name}")
    else:
        console.print(f"[red]Tag not found:[/] {name}")


@main.command()
def stats() -> None:
    """Show usage statistics."""
    db = get_db()
    statistics = db.get_stats()

    console.print(Panel.fit(
        f"[bold]QuickNav Statistics[/]",
        border_style="cyan"
    ))

    console.print(f"\n[bold]Overview[/]")
    console.print(f"  Total directories: [green]{statistics['total_directories']}[/]")
    console.print(f"  Total tags: [green]{statistics['total_tags']}[/]")
    console.print(f"  Total visits: [green]{statistics['total_visits']}[/]")

    if statistics['most_visited']:
        console.print(f"\n[bold]Most Visited[/]")
        for item in statistics['most_visited'][:5]:
            path = Path(item['path'])
            console.print(f"  [dim]{path.parent}/[/][bold]{path.name}[/] ({item['visits']} visits)")

    if statistics['project_types']:
        console.print(f"\n[bold]Project Types[/]")
        for ptype, count in sorted(statistics['project_types'].items(), key=lambda x: -x[1]):
            console.print(f"  {ptype}: [green]{count}[/]")

    if statistics['tags_distribution']:
        console.print(f"\n[bold]Popular Tags[/]")
        for tag, count in sorted(statistics['tags_distribution'].items(), key=lambda x: -x[1])[:5]:
            console.print(f"  #{tag}: [green]{count}[/]")


@main.command()
@click.argument("output", type=click.Path(), required=False)
def export(output: Optional[str]) -> None:
    """
    Export QuickNav configuration.

    \b
    Examples:
        qn export
        qn export my_quicknav.json
    """
    db = get_db()

    if output:
        output_path = Path(output)
    else:
        output_path = Path.cwd() / "quicknav_export.json"

    db.export_config(output_path)
    console.print(f"[green]✓[/] Exported to: {output_path}")


@main.command()
@click.argument("input", type=click.Path(exists=True))
@click.option("--merge/--replace", default=True, help="Merge with existing or replace")
def import_config(input: str, merge: bool) -> None:
    """
    Import QuickNav configuration.

    \b
    Examples:
        qn import quicknav_export.json
        qn import quicknav_export.json --replace
    """
    db = get_db()
    db.import_config(Path(input), merge=merge)
    action = "Merged" if merge else "Imported"
    console.print(f"[green]✓[/] {action} configuration from: {input}")


@main.command()
@click.option("--force", "-f", is_flag=True, help="Remove without confirmation")
def cleanup(force: bool) -> None:
    """Remove directories that no longer exist on disk."""
    db = get_db()

    if not force:
        # Count how many would be removed
        count = sum(1 for path in db._data["directories"] if not Path(path).exists())
        if count == 0:
            console.print("[green]All directories exist, nothing to clean up[/]")
            return
        if not click.confirm(f"Remove {count} missing directories?"):
            return

    removed = db.cleanup_missing()
    if removed > 0:
        console.print(f"[green]✓[/] Removed {removed} missing directories")
    else:
        console.print("[green]No missing directories found[/]")


@main.command()
def shell() -> None:
    """Print shell integration code."""
    shell_code = '''
# QuickNav shell integration
# Add this to your ~/.bashrc or ~/.zshrc

qn_cd() {
    local dir
    dir=$(qn go "$1" --print 2>/dev/null)
    if [[ -n "$dir" && -d "$dir" ]]; then
        cd "$dir"
    else
        echo "Directory not found: $1" >&2
        return 1
    fi
}

# Short alias
alias q='qn_cd'

# Tab completion
_qn_complete() {
    local cur="${COMP_WORDS[COMP_CWORD]}"
    COMPREPLY=($(compgen -W "$(qn list --print-aliases 2>/dev/null)" -- "$cur"))
}

complete -F _qn_complete qn_cd q 2>/dev/null || true
'''
    console.print(shell_code)


if __name__ == "__main__":
    main()
