from rich.console import Console
from rich.theme import Theme

_theme = Theme({
    "info":    "cyan",
    "success": "green bold",
    "warning": "yellow",
    "error":   "red bold",
    "portal":  "magenta bold",
    "step":    "blue",
})

console = Console(theme=_theme)


def portal(name: str):
    console.print(f"\n[portal]▶ {name}[/portal]")


def step(msg: str):
    console.print(f"  [step]{msg}[/step]")


def success(msg: str):
    console.print(f"  [success]✓ {msg}[/success]")


def warn(msg: str):
    console.print(f"  [warning]⚠ {msg}[/warning]")


def error(msg: str):
    console.print(f"  [error]✗ {msg}[/error]")


def info(msg: str):
    console.print(f"  [info]{msg}[/info]")
