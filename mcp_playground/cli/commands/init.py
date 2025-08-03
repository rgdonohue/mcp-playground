"""Initialize command for creating new workflows"""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.prompt import Prompt, Confirm

from mcp_playground.core.templates import WorkflowTemplate, TemplateManager

app = typer.Typer()
console = Console()


@app.command()
def workflow(
    name: str = typer.Argument(..., help="Name of the workflow to create"),
    template: Optional[str] = typer.Option(
        None, "--template", "-t", help="Template to use (default: basic)"
    ),
    directory: Optional[Path] = typer.Option(
        None, "--dir", "-d", help="Directory to create workflow in"
    ),
    force: bool = typer.Option(
        False, "--force", "-f", help="Overwrite existing workflow"
    )
):
    """Initialize a new workflow from a template"""
    
    # Set default directory
    if directory is None:
        directory = Path.cwd() / name
    
    # Check if directory exists
    if directory.exists() and not force:
        if not Confirm.ask(f"Directory '{directory}' exists. Continue?"):
            console.print("❌ Cancelled")
            raise typer.Exit(1)
    
    # Get available templates
    template_manager = TemplateManager()
    available_templates = template_manager.list_templates()
    
    # Select template
    if template is None:
        console.print("\n[bold]Available Templates:[/bold]")
        for i, tmpl in enumerate(available_templates, 1):
            console.print(f"  {i}. {tmpl.name} - {tmpl.description}")
        
        choice = Prompt.ask(
            "Select template", 
            choices=[str(i) for i in range(1, len(available_templates) + 1)],
            default="1"
        )
        template = available_templates[int(choice) - 1].name
    
    # Create workflow
    try:
        template_manager.create_workflow(name, template, directory)
        
        console.print(f"✅ Created workflow '[bold green]{name}[/bold green]' in {directory}")
        console.print(f"\n[dim]Next steps:[/dim]")
        console.print(f"  cd {directory}")
        console.print(f"  mcp-playground test")
        console.print(f"  mcp-playground run")
        
    except Exception as e:
        console.print(f"❌ Failed to create workflow: {e}")
        raise typer.Exit(1)


@app.command()
def project(
    name: str = typer.Argument(..., help="Name of the project"),
    directory: Optional[Path] = typer.Option(
        None, "--dir", "-d", help="Directory to create project in"
    )
):
    """Initialize a new MCP Playground project"""
    
    if directory is None:
        directory = Path.cwd() / name
    
    try:
        # Create project structure
        directory.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (directory / "workflows").mkdir(exist_ok=True)
        (directory / "data").mkdir(exist_ok=True)
        (directory / "outputs").mkdir(exist_ok=True)
        (directory / "logs").mkdir(exist_ok=True)
        
        # Create project config
        project_config = {
            "name": name,
            "version": "1.0.0",
            "description": f"MCP Playground project: {name}",
            "workflows_dir": "workflows",
            "data_dir": "data", 
            "outputs_dir": "outputs",
            "logs_dir": "logs"
        }
        
        import yaml
        with open(directory / "project.yaml", "w") as f:
            yaml.dump(project_config, f, default_flow_style=False)
        
        # Create .gitignore
        gitignore_content = """
# MCP Playground
outputs/
logs/
*.log

# Data files
data/*.tif
data/*.shp
data/*.geojson

# Python
__pycache__/
*.pyc
.env
"""
        with open(directory / ".gitignore", "w") as f:
            f.write(gitignore_content.strip())
        
        console.print(f"✅ Created project '[bold green]{name}[/bold green]' in {directory}")
        console.print(f"\n[dim]Project structure:[/dim]")
        console.print(f"  {name}/")
        console.print(f"  ├── project.yaml")
        console.print(f"  ├── workflows/")
        console.print(f"  ├── data/")
        console.print(f"  ├── outputs/")
        console.print(f"  └── logs/")
        
    except Exception as e:
        console.print(f"❌ Failed to create project: {e}")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()