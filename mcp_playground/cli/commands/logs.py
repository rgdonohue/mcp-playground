"""Logs command for viewing execution history"""

from pathlib import Path
from typing import Optional
import json
from datetime import datetime

import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text

app = typer.Typer()
console = Console()


@app.command()
def list(
    workflow_path: Optional[Path] = typer.Argument(
        None, help="Path to workflow directory"
    ),
    limit: int = typer.Option(
        10, "--limit", "-n", help="Number of recent executions to show"
    )
):
    """List recent workflow executions"""
    
    if workflow_path is None:
        workflow_path = Path.cwd()
    
    logs_dir = workflow_path / "logs"
    
    if not logs_dir.exists():
        console.print("❌ No logs directory found")
        raise typer.Exit(1)
    
    # Find log files
    log_files = list(logs_dir.glob("execution_*.log"))
    log_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    if not log_files:
        console.print("📭 No execution logs found")
        return
    
    console.print(f"[bold]Recent Executions[/bold] (showing {min(limit, len(log_files))})")
    
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("ID", style="cyan", width=8)
    table.add_column("Time", style="green")
    table.add_column("Status", justify="center")
    table.add_column("Duration", justify="right")
    table.add_column("Steps", justify="right")
    
    for log_file in log_files[:limit]:
        try:
            # Parse log file name for basic info
            execution_id = log_file.stem.replace("execution_", "")[:8]
            timestamp = datetime.fromtimestamp(log_file.stat().st_mtime)
            
            # Try to read execution result
            result_file = logs_dir / f"result_{execution_id}.json"
            if result_file.exists():
                with open(result_file, 'r') as f:
                    result = json.load(f)
                
                status = "✅ Success" if result.get("success") else "❌ Failed"
                duration = f"{result.get('total_time', 0):.1f}s"
                steps = str(len(result.get('completed_steps', [])))
            else:
                status = "⚠️ Unknown"
                duration = "-"
                steps = "-"
            
            table.add_row(
                execution_id,
                timestamp.strftime("%Y-%m-%d %H:%M"),
                status,
                duration,
                steps
            )
            
        except Exception:
            # Skip problematic log files
            continue
    
    console.print(table)
    console.print(f"\n[dim]Use 'mcp-playground logs show <id>' for details[/dim]")


@app.command()
def show(
    execution_id: str = typer.Argument(..., help="Execution ID to show details for"),
    workflow_path: Optional[Path] = typer.Argument(
        None, help="Path to workflow directory"  
    ),
    follow: bool = typer.Option(
        False, "--follow", "-f", help="Follow log output (for running executions)"
    )
):
    """Show detailed logs for a specific execution"""
    
    if workflow_path is None:
        workflow_path = Path.cwd()
    
    logs_dir = workflow_path / "logs"
    
    # Find matching log files (support partial IDs)
    log_files = list(logs_dir.glob(f"execution_{execution_id}*.log"))
    
    if not log_files:
        console.print(f"❌ No logs found for execution ID: {execution_id}")
        raise typer.Exit(1)
    
    if len(log_files) > 1:
        console.print(f"⚠️  Multiple logs match '{execution_id}'. Please be more specific:")
        for log_file in log_files:
            console.print(f"  {log_file.stem}")
        raise typer.Exit(1)
    
    log_file = log_files[0]
    full_id = log_file.stem.replace("execution_", "")
    
    console.print(f"[bold]Execution Log: {full_id}[/bold]")
    console.print(f"File: {log_file}")
    console.print("-" * 60)
    
    try:
        with open(log_file, 'r') as f:
            for line in f:
                # Color-code log levels
                if "ERROR" in line:
                    console.print(line.rstrip(), style="red")
                elif "WARNING" in line:
                    console.print(line.rstrip(), style="yellow")
                elif "INFO" in line:
                    console.print(line.rstrip(), style="blue")
                else:
                    console.print(line.rstrip())
    
    except Exception as e:
        console.print(f"❌ Failed to read log file: {e}")
        raise typer.Exit(1)


@app.command()
def clean(
    workflow_path: Optional[Path] = typer.Argument(
        None, help="Path to workflow directory"
    ),
    days: int = typer.Option(
        7, "--days", help="Delete logs older than N days"
    ),
    force: bool = typer.Option(
        False, "--force", "-f", help="Skip confirmation"
    )
):
    """Clean up old log files"""
    
    if workflow_path is None:
        workflow_path = Path.cwd()
    
    logs_dir = workflow_path / "logs"
    
    if not logs_dir.exists():
        console.print("❌ No logs directory found")
        raise typer.Exit(1)
    
    # Find old log files
    cutoff_time = datetime.now().timestamp() - (days * 24 * 60 * 60)
    old_files = []
    
    for log_file in logs_dir.glob("*.log"):
        if log_file.stat().st_mtime < cutoff_time:
            old_files.append(log_file)
    
    for result_file in logs_dir.glob("result_*.json"):
        if result_file.stat().st_mtime < cutoff_time:
            old_files.append(result_file)
    
    if not old_files:
        console.print(f"✅ No log files older than {days} days found")
        return
    
    console.print(f"Found {len(old_files)} log files older than {days} days:")
    for f in old_files[:5]:  # Show first 5
        console.print(f"  {f.name}")
    if len(old_files) > 5:
        console.print(f"  ... and {len(old_files) - 5} more")
    
    if not force:
        if not typer.confirm(f"Delete {len(old_files)} old log files?"):
            console.print("❌ Cancelled")
            raise typer.Exit(0)
    
    # Delete files
    deleted_count = 0
    for log_file in old_files:
        try:
            log_file.unlink()
            deleted_count += 1
        except Exception as e:
            console.print(f"⚠️  Failed to delete {log_file}: {e}")
    
    console.print(f"✅ Deleted {deleted_count} log files")


if __name__ == "__main__":
    app()