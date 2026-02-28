"""
main.py — Red Team Crew Entry Point
Usage:
  python main.py --target 192.168.1.100
  python main.py --target 192.168.1.0/24 --scope "192.168.1.0/24" --output ./reports
  python main.py --target example.com --scope example.com
"""
import argparse
import sys
import os

from rich.console import Console
from rich.panel import Panel
from dotenv import load_dotenv

load_dotenv()
console = Console()


def print_banner():
    console.print(Panel(
        """[bold red]
██████╗ ███████╗██████╗     ████████╗███████╗ █████╗ ███╗   ███╗
██╔══██╗██╔════╝██╔══██╗    ╚══██╔══╝██╔════╝██╔══██╗████╗ ████║
██████╔╝█████╗  ██║  ██║       ██║   █████╗  ███████║██╔████╔██║
██╔══██╗██╔══╝  ██║  ██║       ██║   ██╔══╝  ██╔══██║██║╚██╔╝██║
██║  ██║███████╗██████╔╝       ██║   ███████╗██║  ██║██║ ╚═╝ ██║
╚═╝  ╚═╝╚══════╝╚═════╝        ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝
[/bold red]
[bold cyan]CrewAI Automated Penetration Testing Framework[/bold cyan]
[dim]⚠  For authorized testing only. Ensure written permission before use.[/dim]""",
        border_style="red"
    ))


def parse_args():
    parser = argparse.ArgumentParser(
        description="Red Team Crew — AI-driven penetration testing"
    )
    parser.add_argument(
        "--target", "-t",
        required=False,
        default=os.getenv("TARGET_IP", ""),
        help="Target IP, hostname, or CIDR (or set TARGET_IP in .env)"
    )
    parser.add_argument(
        "--scope", "-s",
        default="",
        help="Authorized scope (CIDR or hostname). Defaults to target."
    )
    parser.add_argument(
        "--output", "-o",
        default=os.getenv("OUTPUT_DIR", "./reports"),
        help="Directory for reports and trace logs (default: ./reports)"
    )
    return parser.parse_args()


def main():
    print_banner()
    args = parse_args()

    if not args.target:
        console.print("[bold red]Error:[/bold red] --target is required.")
        console.print("  Example: python main.py --target 192.168.1.100")
        sys.exit(1)

    scope = args.scope or args.target

    console.print(f"\n[bold]Target :[/bold] [red]{args.target}[/red]")
    console.print(f"[bold]Scope  :[/bold] {scope}")
    console.print(f"[bold]Output :[/bold] {args.output}\n")

    # Late import so config errors surface cleanly
    from crew import RedTeamCrew  # noqa: import inside try for clean error surfacing

    redteam = RedTeamCrew(
        target=args.target,
        scope=scope,
        output_dir=args.output,
    )

    result = redteam.run()

    console.print("\n[bold green]✔ Pentest complete.[/bold green]")
    console.print(f"Report: {args.output}/pentest_report.md")
    return result


if __name__ == "__main__":
    main()
