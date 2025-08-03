"""Status command for checking workflow and system status"""

from pathlib import Path
from typing import Optional
import json

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

app = typer.Typer()
console = Console()


@app.command()
def workflow(
    workflow_path: Optional[Path] = typer.Argument(
        None, help="Path to workflow directory"
    )
):
    """Show status of a workflow"""
    
    if workflow_path is None:
        workflow_path = Path.cwd()
    
    console.print(f"[bold]Workflow Status[/bold]: {workflow_path.name}")
    
    # Check for required files
    config_file = workflow_path / "config.yaml"
    prompt_file = workflow_path / "prompt.yaml"
    
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Component", style="cyan")
    table.add_column("Status", justify="center")
    table.add_column("Details")
    
    # Configuration
    if config_file.exists():
        table.add_row("Configuration", "✅ Found", str(config_file))
    else:
        table.add_row("Configuration", "❌ Missing", "config.yaml not found")
    
    # Prompt template
    if prompt_file.exists():
        table.add_row("Prompt Template", "✅ Found", str(prompt_file))
    else:
        table.add_row("Prompt Template", "❌ Missing", "prompt.yaml not found")
    
    # Input data
    data_dir = workflow_path / "data"
    if data_dir.exists():
        data_files = list(data_dir.glob("*"))
        data_count = len([f for f in data_files if f.is_file()])
        table.add_row("Input Data", "✅ Found", f"{data_count} files in data/")
    else:
        table.add_row("Input Data", "⚠️ No data", "data/ directory missing")
    
    # Output directory
    output_dir = workflow_path / "outputs"
    if output_dir.exists():
        output_files = list(output_dir.glob("*"))
        output_count = len([f for f in output_files if f.is_file()])
        if output_count > 0:
            table.add_row("Outputs", "✅ Generated", f"{output_count} files")
        else:
            table.add_row("Outputs", "📭 Empty", "No outputs generated yet")
    else:
        table.add_row("Outputs", "❌ Missing", "outputs/ directory missing")
    
    # Recent execution
    logs_dir = workflow_path / "logs"
    if logs_dir.exists():
        log_files = list(logs_dir.glob("execution_*.log"))
        if log_files:
            latest_log = max(log_files, key=lambda x: x.stat().st_mtime)
            result_file = logs_dir / f"result_{latest_log.stem.replace('execution_', '')}.json"
            
            if result_file.exists():
                try:
                    with open(result_file, 'r') as f:
                        result = json.load(f)
                    
                    if result.get("success"):
                        status = "✅ Success"
                        details = f"Completed in {result.get('total_time', 0):.1f}s"
                    else:
                        status = "❌ Failed"
                        details = result.get('error', 'Unknown error')
                    
                    table.add_row("Last Execution", status, details)
                except Exception:
                    table.add_row("Last Execution", "⚠️ Unknown", "Could not read result")
            else:
                table.add_row("Last Execution", "🏃 Running", "No result file yet")
        else:
            table.add_row("Last Execution", "📭 None", "No executions found")
    else:
        table.add_row("Last Execution", "📭 None", "No logs directory")
    
    console.print(table)
    
    # Show recommendations
    recommendations = []
    
    if not config_file.exists():
        recommendations.append("Create config.yaml with workflow parameters")
    
    if not prompt_file.exists():
        recommendations.append("Create prompt.yaml with AI instructions")
    
    if not data_dir.exists():
        recommendations.append("Create data/ directory and add input files")
    
    if recommendations:
        console.print(f"\n[bold yellow]Recommendations:[/bold yellow]")
        for rec in recommendations:
            console.print(f"  • {rec}")


@app.command()
def system():
    """Show system status and health"""
    
    console.print("[bold]MCP Playground System Status[/bold]")
    
    # System components table
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Component", style="cyan")
    table.add_column("Status", justify="center")
    table.add_column("Version/Details")
    
    # Python version
    import sys
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    table.add_row("Python", "✅ OK", python_version)
    
    # Docker availability
    try:
        import docker
        client = docker.from_env()
        client.ping()
        docker_version = client.version()['Version']
        table.add_row("Docker", "✅ Available", docker_version)
    except Exception:
        table.add_row("Docker", "❌ Unavailable", "Cannot connect to Docker daemon")
    
    # GDAL availability
    try:
        from osgeo import gdal
        gdal_version = gdal.VersionInfo()
        table.add_row("GDAL", "✅ Available", gdal_version)
    except ImportError:
        table.add_row("GDAL", "❌ Missing", "Install GDAL bindings")
    
    # Disk space
    import shutil
    total, used, free = shutil.disk_usage(Path.cwd())
    free_gb = free // (1024**3)
    total_gb = total // (1024**3)
    
    if free_gb < 5:
        disk_status = "⚠️ Low"
        disk_details = f"{free_gb}GB free of {total_gb}GB (Warning: <5GB)"
    else:
        disk_status = "✅ OK"
        disk_details = f"{free_gb}GB free of {total_gb}GB"
    
    table.add_row("Disk Space", disk_status, disk_details)
    
    console.print(table)
    
    # Show environment info
    env_info = []
    
    # Check for API keys (without showing values)
    import os
    if os.getenv("OPENAI_API_KEY"):
        env_info.append("✅ OpenAI API key configured")
    else:
        env_info.append("⚠️ OpenAI API key not found")
    
    if os.getenv("ANTHROPIC_API_KEY"):
        env_info.append("✅ Anthropic API key configured")
    else:
        env_info.append("⚠️ Anthropic API key not found")
    
    if env_info:
        console.print(f"\n[bold]Environment:[/bold]")
        for info in env_info:
            console.print(f"  {info}")


if __name__ == "__main__":
    app()