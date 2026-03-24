#!/usr/bin/env python3
"""
Ra CLI - The Master Control Program
===================================
A unified tool to manage the AgentScope Game Framework.
"""

import sys
import os
import subprocess
import shutil
import time
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt

console = Console()
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

def print_header():
    console.print(Panel.fit(
        "[bold gold1]SCARAB OF RA[/bold gold1]\n[dim]AgentScope Framework Manager[/dim]",
        border_style="blue"
    ))

def run_command(cmd, desc):
    with console.status(f"[bold green]{desc}...[/bold green]"):
        try:
            result = subprocess.run(cmd, shell=True, check=True, cwd=ROOT_DIR, capture_output=False)
            console.print(f"[green]✔ {desc} Complete[/green]")
            return True
        except subprocess.CalledProcessError as e:
            console.print(f"[red]✘ {desc} Failed[/red]")
            return False

def install_dependencies():
    console.print("[bold]Installing Dependencies...[/bold]")
    run_command("pip install -r requirements.txt", "Pip Install")

def start_server_bg():
    console.print("[bold]Starting Backend Server (Background)...[/bold]")
    # On Windows, start in new window
    if os.name == "nt":
        subprocess.Popen(["start", "python", "scripts/start_server.py"], shell=True, cwd=ROOT_DIR)
    else:
        subprocess.Popen(["python3", "scripts/start_server.py"], shell=True, cwd=ROOT_DIR)
    
    console.print("[yellow]Waiting for server to initialize...[/yellow]")
    time.sleep(5) # Give it time to boot

def play_game():
    # Check if server is running by trying to connect
    import requests
    try:
        requests.get("http://localhost:8000/api/game/state")
    except:
        console.print("[red]Server not running.[/red]")
        if Prompt.ask("Start server now?", choices=["y", "n"]) == "y":
            start_server_bg()
        else:
            return

    console.print("[green]Launching Console Client...[/green]")
    # Use python executable relative to this script
    python_exe = sys.executable
    subprocess.run([python_exe, "scripts/play.py"], cwd=ROOT_DIR)

def run_dev_checks():
    console.print("[bold]Running Security & Lint Scan...[/bold]")
    python_exe = sys.executable
    subprocess.run([python_exe, "scripts/last_once_over.py"], cwd=ROOT_DIR)
    
    console.print("[bold]Running Tests...[/bold]")
    subprocess.run(["pytest", "tests/"], cwd=ROOT_DIR)

def view_docs():
    docs_dir = os.path.join(ROOT_DIR, "docs")
    docs = [f for f in os.listdir(docs_dir) if f.endswith(".md")]
    
    console.print("\n[bold]Available Documentation:[/bold]")
    for i, doc in enumerate(docs):
        console.print(f"{i+1}. {doc}")
    
    choice = Prompt.ask("Select document to read", choices=[str(i+1) for i in range(len(docs))] + ["q"])
    
    if choice != "q":
        path = os.path.join(docs_dir, docs[int(choice)-1])
        with open(path, "r", encoding="utf-8") as f:
            md = Markdown(f.read())
        console.print(md)
        Prompt.ask("Press Enter to return")

def main_menu():
    while True:
        console.clear()
        print_header()
        console.print("\n[bold cyan]1.[/bold cyan] Play Game (Console Client)")
        console.print("[bold cyan]2.[/bold cyan] Start Backend Server")
        console.print("[bold cyan]3.[/bold cyan] Run Dev Checks (Lint/Test)")
        console.print("[bold cyan]4.[/bold cyan] View Documentation")
        console.print("[bold cyan]5.[/bold cyan] Install Dependencies")
        console.print("[bold cyan]0.[/bold cyan] Exit")
        
        choice = Prompt.ask("\nChoose option", choices=["0", "1", "2", "3", "4", "5"])
        
        if choice == "0":
            sys.exit(0)
        elif choice == "1":
            play_game()
        elif choice == "2":
            start_server_bg()
            Prompt.ask("Press Enter to continue")
        elif choice == "3":
            run_dev_checks()
            Prompt.ask("Press Enter to continue")
        elif choice == "4":
            view_docs()
        elif choice == "5":
            install_dependencies()
            Prompt.ask("Press Enter to continue")

if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        console.print("\n[red]Exiting...[/red]")

