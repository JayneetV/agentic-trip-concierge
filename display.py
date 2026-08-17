import sys
import os

# Force UTF-8 output on Windows to avoid cp1252 encoding errors with emoji
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.rule import Rule

console = Console(force_terminal=True)

def print_banner():
    """Prints a styled header banner for the travel concierge."""
    console.print(
        Panel(
            "[bold cyan]✈️  AUTONOMOUS TRIP CONCIERGE WORKFLOW[/bold cyan]\n"
            "[italic dim]Multi-Agent Travel Planning & Logistics Engine[/italic dim]",
            expand=False,
            border_style="cyan"
        )
    )

def print_status_update(step_name: str, message: str, style: str = "bold yellow"):
    """Prints clean step status indicators during graph execution."""
    console.print(f"[{style}]▶ [{step_name}][/{style}] {message}")

def print_final_proposal(markdown_text: str):
    """Renders raw Markdown into beautifully formatted console output."""
    console.print("\n")
    console.print(Rule(title="[bold green]PERSONALIZED TRAVEL PROPOSAL[/bold green]", style="green"))
    console.print("\n")
    
    # Render full markdown with formatting, lists, tables, and headers
    md = Markdown(markdown_text)
    console.print(md)
    
    console.print("\n")
    console.print(Rule(style="green"))