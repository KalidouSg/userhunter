import asyncio
import json
from pathlib import Path
import typer
from rich.console import Console
from rich.live import Live
from rich.table import Table
from src.models import Site, load_sites
from src.checker import CheckResult, pre_flight_check, scan_username
from src.mutator import generate_permutations

app = typer.Typer(
    name="userhunter",
    help="Asynchronous OSINT username reconnaissance tool.",
    add_completion=False,
)
console = Console()


def build_table(username: str, sites: list[Site], statuses: dict[str, CheckResult | None]) -> Table:
    """Builds a Rich table reflecting the current scan state for a username."""
    table = Table(
        title=f"UserHunter Scan: [bold cyan]{username}[/bold cyan]",
        show_header=True,
        header_style="bold magenta",
    )
    table.add_column("Platform", style="bold", width=18)
    table.add_column("Status", width=16)
    table.add_column("Profile URL", style="dim")

    for site in sites:
        res = statuses.get(site.name)
        url_preview = site.url.format(username=username)

        if res is None:
            status_text = "[yellow]Checking...[/yellow]"
        elif res.error:
            status_text = f"[dim red]Error ({res.error})[/dim red]"
        elif res.found:
            status_text = "[bold green]Found[/bold green]"
        else:
            status_text = "[red]Not Found[/red]"

        table.add_row(site.name, status_text, url_preview)

    return table


async def run_all_scans(
    usernames: list[str],
    sites: list[Site],
    concurrency: int,
    timeout: float,
    skip_control: bool,
) -> list[CheckResult]:
    """Runs optional control scan, then live-updating scans for each username."""
    active_sites = sites

    if not skip_control:
        with console.status("[bold yellow]Running pre-flight control scan to eliminate false positives...[/bold yellow]"):
            active_sites, dropped = await pre_flight_check(sites, concurrency, timeout)

        if dropped:
            console.print(
                f"[bold yellow]⚠ Control Scan Warning:[/bold yellow] Dropped {len(dropped)} unreliable site(s) "
                f"due to false positives: [dim]{', '.join(dropped)}[/dim]\n"
            )
        else:
            console.print("[dim]✔ Control scan passed: 0 false positives detected.[/dim]\n")

    all_results: list[CheckResult] = []

    for username in usernames:
        statuses: dict[str, CheckResult | None] = {site.name: None for site in active_sites}

        with Live(build_table(username, active_sites, statuses), console=console, refresh_per_second=10) as live:
            def on_site_complete(result: CheckResult) -> None:
                statuses[result.site_name] = result
                live.update(build_table(username, active_sites, statuses))

            results = await scan_username(
                username=username,
                sites=active_sites,
                concurrency=concurrency,
                timeout=timeout,
                on_complete=on_site_complete,
            )
            all_results.extend(results)

        found_count = sum(1 for r in results if r.found)
        console.print(
            f"[bold green]✔[/bold green] Finished [cyan]{username}[/cyan]: "
            f"[bold]{found_count}[/bold]/{len(active_sites)} profiles found.\n"
        )

    return all_results


@app.command()
def scan(
    usernames: list[str] = typer.Argument(..., help="One or more usernames to search for."),
    mutate: bool = typer.Option(
        False,
        "--mutate",
        "-m",
        help="Automatically generate structural username/name variations.",
    ),
    hints: list[str] | None = typer.Option(
        None,
        "--hint",
        "-H",
        help="Optional clues (e.g., birth year or keyword) to combine with mutated handles.",
    ),
    config: Path = typer.Option(
        Path("data/sites.json"),
        "--config",
        "-c",
        help="Path to the sites JSON configuration file.",
    ),
    concurrency: int = typer.Option(
        20,
        "--concurrency",
        "-n",
        help="Maximum number of simultaneous HTTP requests.",
    ),
    timeout: float = typer.Option(
        10.0,
        "--timeout",
        "-t",
        help="Request timeout in seconds.",
    ),
    output: Path | None = typer.Option(
        None,
        "--output",
        "-o",
        help="Optional path to save found results as JSON.",
    ),
    skip_control: bool = typer.Option(
        False,
        "--skip-control",
        help="Skip the pre-flight false-positive control scan.",
    ),
) -> None:
    """Search for one or more usernames across configured platforms."""
    try:
        sites = load_sites(config)
    except Exception as exc:
        console.print(f"[bold red]Configuration Error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    target_list: list[str] = []
    for u in usernames:
        if mutate:
            target_list.extend(generate_permutations(u, extra_hints=hints))
        else:
            target_list.append(u)

    # Deduplicate target list while preserving order
    target_list = list(dict.fromkeys(target_list))

    if mutate:
        console.print(f"[bold cyan]Generated variations:[/bold cyan] {', '.join(target_list)}\n")

    results = asyncio.run(run_all_scans(target_list, sites, concurrency, timeout, skip_control))

    if output:
        found_only = [
            {
                "username": r.username,
                "site": r.site_name,
                "url": r.url,
            }
            for r in results
            if r.found
        ]
        output.write_text(json.dumps(found_only, indent=2), encoding="utf-8")
        console.print(f"[bold blue]Saved {len(found_only)} found profiles to {output}[/bold blue]")


if __name__ == "__main__":
    app()