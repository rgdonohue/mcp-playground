"""Run command for executing workflows"""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, BarColumn, TextColumn, TimeElapsedColumn

from mcp_playground.core.workflow import WorkflowEngine
from mcp_playground.core.executor import SafeExecutor
from mcp_playground.ai.config import create_default_ai_manager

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
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Show what would be executed without running"
    ),
    force: bool = typer.Option(
        False, "--force", "-f", help="Skip confirmation prompts"
    )
):
    """Execute a workflow with full processing"""
    
    # Set default workflow path
    if workflow_path is None:
        workflow_path = Path.cwd()
    
    console.print(f"🚀 Running workflow in: [bold blue]{workflow_path}[/bold blue]")
    
    try:
        # Load and validate workflow
        engine = WorkflowEngine(workflow_path)
        workflow = engine.load_workflow(config_file=config)
        
        validation_result = engine.validate_workflow(workflow)
        if not validation_result.is_valid:
            console.print(f"❌ Validation failed:")
            for issue in validation_result.errors + validation_result.critical_issues:
                console.print(f"  • {issue.message}")
                if issue.suggestion:
                    console.print(f"    💡 {issue.suggestion}")
            raise typer.Exit(1)
        
        # Show validation warnings
        if validation_result.warnings:
            console.print(f"⚠️  Validation warnings:")
            for warning in validation_result.warnings:
                console.print(f"  • {warning.message}")
                if warning.suggestion:
                    console.print(f"    💡 {warning.suggestion}")
            console.print()
        
        # Confirm execution unless forced
        if not force and not dry_run:
            console.print(f"\n[yellow]⚠️  About to execute workflow '{workflow.name}'[/yellow]")
            console.print(f"Steps: {len(workflow.steps)}")
            console.print(f"Outputs will be written to: {workflow_path / 'outputs'}")
            
            if not typer.confirm("Continue with execution?"):
                console.print("❌ Cancelled")
                raise typer.Exit(0)
        
        # Execute workflow with AI integration
        ai_manager = create_default_ai_manager()
        executor = SafeExecutor(workflow_path, ai_manager=ai_manager)
        
        with Progress(
            TextColumn("[progress.description]"),
            BarColumn(),
            TextColumn("[progress.percentage]"),
            TimeElapsedColumn(),
            console=console
        ) as progress:
            
            if dry_run:
                console.print("\n[bold yellow]DRY RUN MODE - No actual execution[/bold yellow]")
            
            task = progress.add_task(
                f"Executing {workflow.name}...",
                total=len(workflow.steps)
            )
            
            result = executor.execute_workflow(
                workflow,
                dry_run=dry_run,
                progress_callback=lambda step: progress.advance(task)
            )
        
        # Display results
        if result.success:
            console.print(f"\n[bold green]✅ Workflow completed successfully[/bold green]")
            console.print(f"Execution time: {result.total_time:.1f}s")
            console.print(f"Steps completed: {len(result.completed_steps)}")
            
            if result.outputs:
                console.print(f"\n[bold]Generated outputs:[/bold]")
                for output in result.outputs:
                    console.print(f"  📄 {output}")
        else:
            console.print(f"\n[bold red]❌ Workflow failed[/bold red]")
            console.print(f"Error: {result.error}")
            console.print(f"Failed at step: {result.failed_step}")
            
            # Show logs location
            log_file = workflow_path / "logs" / f"execution_{result.execution_id}.log"
            console.print(f"\n[dim]Check logs: {log_file}[/dim]")
            
            raise typer.Exit(1)
        
    except FileNotFoundError:
        console.print("❌ Workflow not found. Use 'mcp-playground init' to create one.")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"❌ Execution failed: {e}")
        raise typer.Exit(1)


@app.command()
def step(
    step_name: str = typer.Argument(..., help="Name of the step to run"),
    workflow_path: Optional[Path] = typer.Argument(
        None, help="Path to workflow directory"
    )
):
    """Execute a single step from a workflow"""
    
    if workflow_path is None:
        workflow_path = Path.cwd()
    
    console.print(f"🎯 Running step '[bold green]{step_name}[/bold green]'")
    
    try:
        engine = WorkflowEngine(workflow_path)
        workflow = engine.load_workflow()
        
        # Find the step
        step = None
        for s in workflow.steps:
            if s.name == step_name:
                step = s
                break
        
        if step is None:
            console.print(f"❌ Step '{step_name}' not found in workflow")
            available_steps = [s.name for s in workflow.steps]
            console.print(f"Available steps: {', '.join(available_steps)}")
            raise typer.Exit(1)
        
        # Execute single step
        executor = SafeExecutor(workflow_path)
        result = executor.execute_step(step)
        
        if result.success:
            console.print(f"✅ Step completed in {result.execution_time:.1f}s")
            if result.output:
                console.print(f"Output: {result.output}")
        else:
            console.print(f"❌ Step failed: {result.error}")
            raise typer.Exit(1)
            
    except Exception as e:
        console.print(f"❌ Step execution failed: {e}")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()