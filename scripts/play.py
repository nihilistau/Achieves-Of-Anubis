"""
Scarab of Ra - Console Client (TUI)
===================================

A rich-text based terminal interface for playing Scarab of Ra.
This client connects to the local backend API or runs in standalone mode.

Usage:
    python scripts/play.py
"""

import sys
import os
import requests
import json
import time
from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.prompt import Prompt
from rich.text import Text
from rich.table import Table
from rich.live import Live

# Ensure src is in python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

API_URL = "http://localhost:8000/api"
console = Console()

class GameClient:
    def __init__(self):
        self.state = {}
        self.history = []
        self.running = True

    def connect(self):
        """Check if backend is running"""
        try:
            res = requests.get(f"{API_URL}/game/state")
            if res.status_code == 200:
                self.state = res.json()
                return True
        except requests.exceptions.ConnectionError:
            return False
        return False

    def render_map(self) -> Panel:
        """Render a crude ASCII map based on current state"""
        # In a real TUI, we'd parse the grid. For now, show location.
        loc = self.state.get("location", "Unknown")
        
        grid = Table.grid(expand=True)
        grid.add_column(justify="center")
        grid.add_row(f"[bold yellow]{loc}[/bold yellow]")
        
        # Simple compass
        compass = """
              N
              |
          W --+-- E
              |
              S
        """
        grid.add_row(compass)
        return Panel(grid, title="Map", border_style="blue")

    def render_stats(self) -> Panel:
        """Render player stats"""
        stats = Table.grid(padding=1)
        stats.add_column(style="cyan", justify="right")
        stats.add_column(style="magenta")
        
        hp = self.state.get("hp", 100)
        food = self.state.get("food", 100)
        water = self.state.get("water", 100)
        oil = self.state.get("oil", 100)
        gold = self.state.get("gold", 0)
        
        stats.add_row("HP:", f"{hp}/100")
        stats.add_row("Food:", f"{food}/100")
        stats.add_row("Water:", f"{water}/100")
        stats.add_row("Oil:", f"{oil}/1000")
        stats.add_row("Gold:", f"{gold}")
        
        return Panel(stats, title="Vitals", border_style="red")

    def render_history(self) -> Panel:
        """Render the narrative log"""
        # Get last 10 entries
        log = self.state.get("history", [])[-10:]
        text = Text()
        for entry in log:
            if entry.startswith("GM:"):
                text.append(entry[4:] + "\n", style="green")
            elif entry.startswith("System:"):
                text.append(entry[8:] + "\n", style="dim white")
            else:
                text.append(entry + "\n", style="white")
                
        return Panel(text, title="Journal", border_style="green")

    def render_inventory(self) -> Panel:
        inv = self.state.get("inventory", [])
        table = Table(show_header=False, box=None)
        
        if not inv:
            table.add_row("[dim]Empty[/dim]")
        else:
            for item in inv:
                if item:
                    # Handle missing name safely
                    name = item.get("name", "???")
                    table.add_row(name)
                else:
                    table.add_row("[dim]---[/dim]")
                    
        return Panel(table, title="Backpack", border_style="yellow")

    def get_layout(self) -> Layout:
        layout = Layout()
        layout.split_column(
            Layout(name="top", ratio=3),
            Layout(name="bottom", ratio=1)
        )
        layout["top"].split_row(
            Layout(name="left", ratio=1),
            Layout(name="center", ratio=2),
            Layout(name="right", ratio=1)
        )
        
        layout["left"].update(self.render_stats())
        layout["center"].update(self.render_history())
        layout["right"].update(self.render_map())
        layout["bottom"].update(self.render_inventory())
        
        return layout

    def send_command(self, cmd):
        try:
            res = requests.post(f"{API_URL}/game/action", json={"action": cmd})
            if res.status_code == 200:
                data = res.json()
                self.state = data["state"]
                # Narrative is in history
            else:
                self.state["history"].append(f"System: Error {res.status_code}")
        except Exception as e:
            self.state["history"].append(f"System: Connection Error {e}")

    def loop(self):
        console.clear()
        
        if not self.connect():
            console.print("[bold red]Error:[/bold red] Could not connect to backend server.")
            console.print(f"Make sure the server is running at {API_URL}")
            return

        # Simple REPL for now since Live display is complex to get right in a single script
        # without async input handling
        console.print("[bold green]Connected to Scarab of Ra![/bold green]")
        
        while self.running:
            console.clear()
            # Render Components
            layout = self.get_layout()
            console.print(layout)
            
            # Input
            cmd = Prompt.ask("\n> ")
            
            if cmd.lower() in ["quit", "exit"]:
                self.running = False
            else:
                self.send_command(cmd)

if __name__ == "__main__":
    client = GameClient()
    client.loop()
