import asyncio
import json
from pathlib import Path
import typer
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from src.models import DEFAULT_CONFIG_PATH, Site, load_sites
from src.checker import CheckResult, ProxyManager, pre_flight_check, scan_username
from src.correlator import correlate_avatars
from src.database import HistoryDB, ScanChange
from src.mutator import generate_permutations
from src.pivoter import extract_email_prefix, harvest_pivot_artifacts
from src.updater import sync_whatsmyname

BANNER = r"""[bold cyan]
  _   _               _   _             _
 | | | |___  ___ _ __| | | |_   _ _ __ | |_ ___ _ __
 | | | / __|/ _ \ '__| |_| | | | | '_ \| __/ _ \ '__|
 | |_| \__ \  __/ |  |  _  | |_| | | | | ||  __/ |
  \___/|___/\___|_|  |_| |_|\__,_|_| |_|\__\___|_|
[/bold cyan][dim]  Asynchronous OSINT Username Reconnaissance Tool[/dim]"""

app = typer.Typer(
    name="userhunter",
    help="Asynchronous OSINT username reconnaissance tool.",
    add_completion=False,
)
console = Console()


def print_banner() -> None:
    console.print(Panel.fit(BANNER, border_style="cyan", padding=(0, 2)))
    console.print()


def build_table(username: str, sites: list[Site], statuses: dict[str, CheckResult | None]) -> Table:
    """Builds a Rich table reflecting the current scan state for a username."""
    table = Table(
        title=f"Target: [bold cyan]{username}[/bold cyan]",
        show_header=True,
        header_style="bold magenta",
    )
    table.add_column("Platform", style="bold", width=22)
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
    proxy_manager: ProxyManager | None = None,
    use_cache: bool = True,
) -> tuple[list[CheckResult], list[ScanChange]]:
    """Runs optional control scan, checks 24h SQLite cache, and executes live scans."""
    db = HistoryDB()
    all_results: list[CheckResult] = []
    all_changes: list[ScanChange] = []
    active_sites: list[Site] | None = None

    for username in usernames:
        cached_map: dict[str, CheckResult] = {}
        if use_cache:
            cached_map = db.get_fresh_cache(username, [s.name for s in sites])

        sites_to_scan = [s for s in sites if s.name not in cached_map]

        if cached_map:
            console.print(
                f"[bold blue]⚡ Cache Hit:[/bold blue] Loaded [bold]{len(cached_map)}[/bold] recent results (<24h) "
                f"for [cyan]{username}[/cyan]."
            )

        user_results: list[CheckResult] = list(cached_map.values())

        if sites_to_scan:
            if active_sites is None:
                if not skip_control:
                    with console.status("[bold yellow]Running pre-flight control scan to eliminate false positives...[/bold yellow]"):
                        active_sites, dropped = await pre_flight_check(sites_to_scan, concurrency, timeout, proxy_manager)

                    if dropped:
                        console.print(
                            f"[bold yellow]⚠ Control Scan Warning:[/bold yellow] Dropped {len(dropped)} unreliable site(s) "
                            f"due to false positives: [dim]{', '.join(dropped[:10])}{'...' if len(dropped) > 10 else ''}[/dim]\n"
                        )
                    else:
                        console.print("[dim]✔ Control scan passed: 0 false positives detected.[/dim]\n")
                else:
                    active_sites = sites_to_scan

            target_sites = [s for s in active_sites if s.name in {x.name for x in sites_to_scan}]
            statuses: dict[str, CheckResult | None] = {site.name: None for site in target_sites}

            with Live(build_table(username, target_sites, statuses), console=console, refresh_per_second=10) as live:
                def on_site_complete(result: CheckResult) -> None:
                    statuses[result.site_name] = result
                    live.update(build_table(username, target_sites, statuses))

                fresh_results = await scan_username(
                    username=username,
                    sites=target_sites,
                    concurrency=concurrency,
                    timeout=timeout,
                    on_complete=on_site_complete,
                    proxy_manager=proxy_manager,
                )

            changes = db.save_and_detect_changes(fresh_results)
            all_changes.extend(changes)
            user_results.extend(fresh_results)

        all_results.extend(user_results)
        found_count = sum(1 for r in user_results if r.found)
        console.print(
            f"[bold green]✔[/bold green] Finished [cyan]{username}[/cyan]: "
            f"[bold]{found_count}[/bold]/{len(user_results)} profiles found.\n"
        )

    return all_results, all_changes


@app.command("scan")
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
        DEFAULT_CONFIG_PATH,
        "--config",
        "-c",
        help="Path to the sites JSON configuration file.",
    ),
    concurrency: int = typer.Option(
        30,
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
    only_found: bool = typer.Option(
        False,
        "--found",
        "-f",
        help="Only show found profiles in the final summary.",
    ),
    proxies: Path | None = typer.Option(
        None,
        "--proxies",
        "-p",
        help="Optional path to a text file of HTTP/SOCKS5 proxies (one per line).",
    ),
    no_cache: bool = typer.Option(
        False,
        "--no-cache",
        help="Ignore the 24-hour SQLite cache and force fresh HTTP checks.",
    ),
    correlate: bool = typer.Option(
        False,
        "--correlate",
        "-C",
        help="Download profile avatars and link accounts sharing the same image (pHash).",
    ),
) -> None:
    """Search for one or more usernames across configured platforms."""
    print_banner()

    try:
        sites = load_sites(config)
    except Exception as exc:
        console.print(f"[bold red]Configuration Error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    try:
        proxy_manager = ProxyManager.from_file(proxies)
    except Exception as exc:
        console.print(f"[bold red]Proxy Error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    if proxy_manager.proxies:
        console.print(f"[bold cyan]Proxy Rotation Enabled:[/bold cyan] Loaded {len(proxy_manager.proxies)} proxies.\n")

    target_list: list[str] = []
    for u in usernames:
        if mutate:
            target_list.extend(generate_permutations(u, extra_hints=hints))
        else:
            target_list.append(u)

    target_list = list(dict.fromkeys(target_list))

    if mutate:
        console.print(f"[bold cyan]Generated variations:[/bold cyan] {', '.join(target_list)}\n")

    results, changes = asyncio.run(
        run_all_scans(
            target_list,
            sites,
            concurrency,
            timeout,
            skip_control,
            proxy_manager,
            use_cache=not no_cache,
        )
    )

    if changes:
        alert_table = Table(title="🚨 Historical Change Alerts", header_style="bold yellow")
        alert_table.add_column("Event", style="bold")
        alert_table.add_column("Username", style="cyan")
        alert_table.add_column("Platform", style="bold")
        alert_table.add_column("URL")
        for ch in changes:
            badge = "[bold green]+ NEW ACCOUNT[/bold green]" if ch.change_type == "NEW_ACCOUNT" else "[bold red]- REMOVED[/bold red]"
            alert_table.add_row(badge, ch.username, ch.site_name, ch.url)
        console.print(alert_table)
        console.print()

    if correlate:
        found_profiles = [r for r in results if r.found]
        if len(found_profiles) >= 2:
            with console.status("[bold yellow]Analyzing profile avatars for visual matches (pHash)...[/bold yellow]"):
                match_groups = asyncio.run(correlate_avatars(found_profiles, concurrency=10, timeout=timeout))

            if match_groups:
                corr_table = Table(title="🔗 Visual Avatar Correlation (Matching Profile Photos)", header_style="bold cyan")
                corr_table.add_column("Avatar pHash", style="dim")
                corr_table.add_column("Linked Accounts", style="bold green")
                for grp in match_groups:
                    linked = ", ".join(f"{acc.site_name} ({acc.username})" for acc in grp.accounts)
                    corr_table.add_row(grp.phash, linked)
                console.print(corr_table)
                console.print()
            else:
                console.print("[dim]No matching profile avatars detected across found accounts.[/dim]\n")

    if only_found:
        found_results = [r for r in results if r.found]
        summary_table = Table(title="Confirmed Profiles", header_style="bold green")
        summary_table.add_column("Username", style="cyan")
        summary_table.add_column("Platform", style="bold")
        summary_table.add_column("URL")
        for r in found_results:
            summary_table.add_row(r.username, r.site_name, r.url)
        console.print(summary_table)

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


@app.command("pivot")
def pivot(
    target: str = typer.Argument(..., help="A username OR an email address (e.g., user@example.com) to pivot from."),
    config: Path = typer.Option(DEFAULT_CONFIG_PATH, "--config", "-c", help="Path to sites JSON."),
    concurrency: int = typer.Option(30, "--concurrency", "-n", help="Max concurrent requests."),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Request timeout in seconds."),
    skip_control: bool = typer.Option(False, "--skip-control", help="Skip pre-flight control scan."),
) -> None:
    """
    Pivot between emails and usernames:
    - Given an email: extracts handle variations and searches across platforms.
    - Given a username: finds profiles and harvests exposed emails & external bio links.
    """
    print_banner()

    try:
        sites = load_sites(config)
    except Exception as exc:
        console.print(f"[bold red]Configuration Error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    if "@" in target:
        prefix = extract_email_prefix(target)
        candidates = generate_permutations(prefix)
        console.print(f"[bold cyan]Email Pivot Detected:[/bold cyan] Extracted handle [bold]{prefix}[/bold] from {target}")
        console.print(f"[bold cyan]Scanning derived handles:[/bold cyan] {', '.join(candidates)}\n")
        target_list = candidates
    else:
        target_list = [target]

    results, _ = asyncio.run(run_all_scans(target_list, sites, concurrency, timeout, skip_control))
    found_profiles = [r for r in results if r.found]

    if not found_profiles:
        console.print("[yellow]No profiles found to extract pivot artifacts from.[/yellow]")
        return

    with console.status("[bold yellow]Harvesting exposed emails and external links from confirmed profiles...[/bold yellow]"):
        findings = asyncio.run(harvest_pivot_artifacts(found_profiles, concurrency=10, timeout=timeout))

    if findings.emails:
        email_table = Table(title="📧 Discovered Email Addresses", header_style="bold green")
        email_table.add_column("Email", style="bold cyan")
        email_table.add_column("Found On", style="dim")
        for email in sorted(findings.emails):
            email_table.add_row(email, ", ".join(findings.source_map.get(email, [])))
        console.print(email_table)
        console.print()
    else:
        console.print("[dim]No public email addresses exposed on discovered pages.[/dim]\n")

    if findings.external_links:
        link_table = Table(title="🌐 External Bio & Cross-Platform Links", header_style="bold magenta")
        link_table.add_column("External URL", style="cyan")
        link_table.add_column("Referenced On", style="dim")
        for link in sorted(findings.external_links)[:25]:
            link_table.add_row(link, ", ".join(findings.source_map.get(link, [])))
        console.print(link_table)
        console.print()


@app.command("update-sites")
def update_sites(
    config: Path = typer.Option(
        DEFAULT_CONFIG_PATH,
        "--config",
        "-c",
        help="Path to the sites JSON file to update.",
    ),
) -> None:
    """Fetch and merge the latest detection rules from WhatsMyName."""
    print_banner()
    with console.status("[bold yellow]Downloading latest site rules from WhatsMyName...[/bold yellow]"):
        try:
            added, total = sync_whatsmyname(config)
        except Exception as exc:
            console.print(f"[bold red]Update Failed:[/bold red] {exc}")
            raise typer.Exit(code=1)

    console.print(
        f"[bold green]✔ Database updated![/bold green] Added [bold cyan]{added}[/bold cyan] new platforms. "
        f"Total configured sites: [bold]{total}[/bold].\n"
    )


if __name__ == "__main__":
    app()