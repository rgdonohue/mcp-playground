"""Test command for dry-run workflow execution"""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from mcp_playground.core.workflow import WorkflowEngine
from mcp_playground.core.executor import DryRunExecutor

app = typer.Typer()
console = Console()


@app.command()
def workflow(
    workflow_path: Optional[Path] = typer.Argument(
        None, help="Path to workflow directory (default: current directory)"
    ),
    config: Optional[str] = typer.Option(
        None, "--config", "-c", help="Configuration file to use"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v", help="Show detailed output"
    )
):
    """Test a workflow with dry-run execution"""
    
    # Set default workflow path
    if workflow_path is None:
        workflow_path = Path.cwd()
    
    console.print(f"🧪 Testing workflow in: [bold blue]{workflow_path}[/bold blue]")
    
    try:
        # Load workflow
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            task = progress.add_task("Loading workflow...", total=None)
            engine = WorkflowEngine(workflow_path)
            workflow = engine.load_workflow(config_file=config)
            progress.update(task, description="✅ Workflow loaded")
            
            task = progress.add_task("Validating configuration...", total=None)
            validation_result = engine.validate_workflow(workflow)
            if not validation_result.is_valid:
                console.print(f"❌ Validation failed: {validation_result.error}")
                raise typer.Exit(1)
            progress.update(task, description="✅ Configuration valid")
            
            task = progress.add_task("Running dry-run execution...", total=None)
            dry_run_executor = DryRunExecutor()
            result = dry_run_executor.execute_workflow(workflow)
            progress.update(task, description="✅ Dry-run completed")
        
        # Display results
        console.print(f"\n[bold green]✅ Test Results[/bold green]")
        console.print(f"Workflow: {workflow.name}")
        console.print(f"Steps: {len(result.steps)}")
        console.print(f"Estimated time: {result.estimated_duration:.1f}s")
        
        if verbose:
            console.print(f"\n[bold]Execution Plan:[/bold]")
            for i, step in enumerate(result.steps, 1):
                status_icon = "✅" if step.will_succeed else "⚠️"
                console.print(f"  {i}. {status_icon} {step.command}")
                if step.warning:
                    console.print(f"     [yellow]Warning: {step.warning}[/yellow]")
        
        # Check for warnings
        warnings = [step for step in result.steps if step.warning]
        if warnings:
            console.print(f"\n[yellow]⚠️  {len(warnings)} warnings detected[/yellow]")
            console.print("[dim]Use --verbose to see details[/dim]")
        
        console.print(f"\n[dim]Ready to run with: mcp-playground run[/dim]")
        
    except FileNotFoundError:
        console.print("❌ Workflow not found. Use 'mcp-playground init' to create one.")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"❌ Test failed: {e}")
        raise typer.Exit(1)


@app.command() 
def config(
    workflow_path: Optional[Path] = typer.Argument(
        None, help="Path to workflow directory"
    )
):
    """Test workflow configuration without execution"""
    
    if workflow_path is None:
        workflow_path = Path.cwd()
    
    console.print(f"🔧 Testing configuration in: [bold blue]{workflow_path}[/bold blue]")
    
    try:
        engine = WorkflowEngine(workflow_path)
        workflow = engine.load_workflow()
        validation_result = engine.validate_workflow(workflow)
        
        if validation_result.is_valid:
            console.print("✅ Configuration is valid")
            
            # Show configuration summary
            console.print(f"\n[bold]Configuration Summary:[/bold]")
            console.print(f"Name: {workflow.name}")
            console.print(f"Version: {workflow.version}")
            console.print(f"Inputs: {len(workflow.inputs)}")
            console.print(f"Parameters: {len(workflow.parameters)}")
            
        else:
            console.print(f"❌ Configuration invalid: {validation_result.error}")
            raise typer.Exit(1)
            
    except Exception as e:
        console.print(f"❌ Configuration test failed: {e}")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()