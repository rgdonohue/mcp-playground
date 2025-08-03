"""Main CLI application for MCP Playground

This module provides the primary command-line interface for workflow management.
"""

import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from mcp_playground import __version__
from mcp_playground.cli.commands import init, test, run, logs, status, validate, ai

# Create the main Typer app
app = typer.Typer(
    name="mcp-playground",
    help="CLI for building, testing, and running modular agentic geospatial workflows",
    add_completion=False,
    rich_markup_mode="rich"
)

# Initialize rich console for output
console = Console()

# Add command groups
app.add_typer(init.app, name="init", help="Initialize new workflows")
app.add_typer(test.app, name="test", help="Test workflows safely")
app.add_typer(run.app, name="run", help="Execute workflows")
app.add_typer(logs.app, name="logs", help="View execution logs")
app.add_typer(status.app, name="status", help="Check workflow status")
app.add_typer(validate.app, name="validate", help="Validate workflow configurations")
app.add_typer(ai.app, name="ai", help="AI integration and testing")


@app.callback()
def main(
    version: Optional[bool] = typer.Option(
        None, "--version", "-v", help="Show version information"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", help="Enable verbose output"
    ),
):
    """
    MCP Playground - The Operating System for Agentic Geospatial Workflows
    
    Build, test, and deploy modular agent workflows (MCPs) for spatial analysis
    with transparency, reproducibility, and safety.
    """
    if version:
        console.print(f"MCP Playground v{__version__}")
        console.print("🌍 Agentic Geospatial Workflows")
        raise typer.Exit()
    
    if verbose:
        console.print(f"[dim]MCP Playground v{__version__} - Verbose mode enabled[/dim]")


@app.command()
def info():
    """Show system information and status"""
    console.print("\n[bold blue]MCP Playground System Information[/bold blue]")
    
    # Create info table
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Component", style="cyan")
    table.add_column("Status", justify="center")
    table.add_column("Details", style="dim")
    
    # Version info
    table.add_row("Version", f"v{__version__}", "Current release")
    
    # Check for configuration
    config_path = Path.cwd() / "config.yaml"
    config_status = "✅ Found" if config_path.exists() else "❌ Missing"
    table.add_row("Configuration", config_status, str(config_path))
    
    # Check for workflows
    workflows_path = Path.cwd() / "workflows"
    workflows_status = "✅ Found" if workflows_path.exists() else "❌ Missing"
    table.add_row("Workflows", workflows_status, str(workflows_path))
    
    # Check sandbox availability
    try:
        import docker
        docker_client = docker.from_env()
        docker_client.ping()
        sandbox_status = "✅ Available"
        sandbox_details = "Docker daemon running"
    except Exception:
        sandbox_status = "❌ Unavailable" 
        sandbox_details = "Docker not accessible"
    
    table.add_row("Sandbox", sandbox_status, sandbox_details)
    
    console.print(table)
    console.print("\n[dim]Use 'mcp-playground init' to get started[/dim]")


if __name__ == "__main__":
    app()