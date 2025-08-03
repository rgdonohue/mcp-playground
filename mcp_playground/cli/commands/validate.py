"""Validate command for checking workflow configurations"""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax

from mcp_playground.core.workflow import WorkflowEngine
from mcp_playground.core.validation import SafetyValidator, ValidationLevel

app = typer.Typer()
console = Console()


@app.command()
def config(
    workflow_path: Optional[Path] = typer.Argument(
        None, help="Path to workflow directory (default: current directory)"
    ),
    config_file: Optional[str] = typer.Option(
        None, "--config", "-c", help="Configuration file to use"
    ),
    show_details: bool = typer.Option(
        False, "--details", "-d", help="Show detailed validation information"
    ),
    safety_only: bool = typer.Option(
        False, "--safety", "-s", help="Only run safety validation"
    )
):
    """Validate workflow configuration and prompt templates"""
    
    # Set default workflow path
    if workflow_path is None:
        workflow_path = Path.cwd()
    
    console.print(f"🔍 Validating workflow in: [bold blue]{workflow_path}[/bold blue]")
    
    try:
        # Load workflow
        engine = WorkflowEngine(workflow_path)
        workflow = engine.load_workflow(config_file=config_file)
        
        # Run validation
        if safety_only:
            validator = SafetyValidator()
            result = validator.validate_workflow_safety(workflow, workflow_path)
            console.print("\n🛡️  [bold]Safety Validation Results[/bold]")
        else:
            result = engine.validate_workflow(workflow)
            console.print("\n✅ [bold]Validation Results[/bold]")
        
        # Display overall result
        if result.is_valid:
            console.print(f"[green]✅ Workflow is valid[/green] (Score: {result.score:.1f}/100)")
        else:
            console.print(f"[red]❌ Workflow has issues[/red] (Score: {result.score:.1f}/100)")
        
        # Show issues summary
        if result.issues:
            _show_issues_summary(result)
            
            if show_details:
                _show_detailed_issues(result)
        else:
            console.print("\n[green]🎉 No validation issues found![/green]")
        
        # Show recommendations
        if not safety_only:
            _show_recommendations(result, workflow_path)
        
        # Exit with error code if validation failed
        if not result.is_valid:
            raise typer.Exit(1)
            
    except FileNotFoundError as e:
        console.print(f"❌ File not found: {e}")
        console.print("💡 Use 'mcp-playground init' to create a new workflow")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"❌ Validation failed: {e}")
        raise typer.Exit(1)


@app.command()
def command(
    cmd: str = typer.Argument(..., help="Command to validate for safety"),
    show_suggestions: bool = typer.Option(
        True, "--suggestions/--no-suggestions", help="Show safety suggestions"
    )
):
    """Validate a single command for safety"""
    
    console.print(f"🔍 Validating command: [cyan]{cmd}[/cyan]")
    
    from mcp_playground.core.validation import WorkflowValidator
    validator = WorkflowValidator()
    result = validator.validate_command_safety(cmd)
    
    if result.is_valid:
        console.print(f"[green]✅ Command is safe[/green] (Score: {result.score:.1f}/100)")
    else:
        console.print(f"[red]❌ Command has safety issues[/red] (Score: {result.score:.1f}/100)")
        
        for issue in result.issues:
            level_color = {
                ValidationLevel.CRITICAL: "red",
                ValidationLevel.ERROR: "orange3",
                ValidationLevel.WARNING: "yellow",
                ValidationLevel.INFO: "blue"
            }.get(issue.level, "white")
            
            console.print(f"[{level_color}]{issue.level.value.upper()}[/{level_color}]: {issue.message}")
            
            if show_suggestions and issue.suggestion:
                console.print(f"  💡 {issue.suggestion}")
    
    if not result.is_valid:
        raise typer.Exit(1)


@app.command()
def prompt(
    workflow_path: Optional[Path] = typer.Argument(
        None, help="Path to workflow directory"
    ),
    preview: bool = typer.Option(
        False, "--preview", "-p", help="Show prompt preview with sample data"
    )
):
    """Validate and analyze prompt templates"""
    
    if workflow_path is None:
        workflow_path = Path.cwd()
    
    console.print(f"🔍 Analyzing prompt template in: [bold blue]{workflow_path}[/bold blue]")
    
    try:
        engine = WorkflowEngine(workflow_path)
        workflow = engine.load_workflow()
        
        # Analyze prompt template
        from mcp_playground.core.prompt_engine import PromptEngine, PromptDebugger
        prompt_engine = PromptEngine(workflow_path)
        debugger = PromptDebugger(prompt_engine)
        
        analysis = debugger.analyze_template(workflow.prompt)
        
        # Display analysis results
        console.print("\n📋 [bold]Prompt Analysis[/bold]")
        
        # Create analysis table
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right")
        table.add_column("Status")
        
        # Add analysis rows
        table.add_row(
            "Validation Issues", 
            str(len(analysis['validation_issues'])),
            "✅ OK" if not analysis['validation_issues'] else "❌ Issues"
        )
        table.add_row(
            "Template Variables", 
            str(len(analysis['template_variables'])),
            "✅ OK" if analysis['template_variables'] else "⚠️ None"
        )
        table.add_row(
            "Context Injections", 
            str(analysis['context_injection_count']),
            "✅ OK" if analysis['context_injection_count'] > 0 else "⚠️ None"
        )
        table.add_row(
            "System Prompt Length", 
            f"{analysis['system_prompt_length']} chars",
            "✅ OK" if 100 < analysis['system_prompt_length'] < 2000 else "⚠️ Check"
        )
        table.add_row(
            "Safety Constraints", 
            "Yes" if analysis['has_safety_constraints'] else "No",
            "✅ OK" if analysis['has_safety_constraints'] else "❌ Missing"
        )
        table.add_row(
            "Output Format", 
            "Yes" if analysis['has_output_format'] else "No",
            "✅ OK" if analysis['has_output_format'] else "⚠️ Missing"
        )
        
        console.print(table)
        
        # Show validation issues
        if analysis['validation_issues']:
            console.print("\n❌ [bold red]Validation Issues:[/bold red]")
            for issue in analysis['validation_issues']:
                console.print(f"  • {issue}")
        
        # Show warnings
        if analysis['warnings']:
            console.print("\n⚠️  [bold yellow]Warnings:[/bold yellow]")
            for warning in analysis['warnings']:
                console.print(f"  • {warning}")
        
        # Show template variables
        if analysis['template_variables']:
            console.print("\n📝 [bold]Template Variables:[/bold]")
            for var in analysis['template_variables']:
                console.print(f"  • {var}")
        
        # Show preview if requested
        if preview:
            console.print("\n🔍 [bold]Prompt Preview:[/bold]")
            preview_text = prompt_engine.preview_prompt(workflow.prompt)
            
            # Syntax highlight the preview
            syntax = Syntax(preview_text, "yaml", theme="monokai", line_numbers=False)
            console.print(Panel(syntax, title="Generated Prompt Preview", border_style="blue"))
        
        # Exit with error if there are validation issues
        if analysis['validation_issues']:
            raise typer.Exit(1)
            
    except Exception as e:
        console.print(f"❌ Prompt analysis failed: {e}")
        raise typer.Exit(1)


def _show_issues_summary(result):
    """Show a summary table of validation issues"""
    
    # Count issues by level
    issue_counts = {}
    for issue in result.issues:
        level = issue.level.value
        issue_counts[level] = issue_counts.get(level, 0) + 1
    
    if issue_counts:
        console.print("\n📊 [bold]Issues Summary:[/bold]")
        
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Level", style="cyan")
        table.add_column("Count", justify="right")
        table.add_column("Impact")
        
        level_impacts = {
            'critical': ('🔴', 'Blocks execution'),
            'error': ('🟠', 'Prevents success'),
            'warning': ('🟡', 'May cause issues'),
            'info': ('🔵', 'Informational')
        }
        
        for level, count in issue_counts.items():
            icon, impact = level_impacts.get(level, ('⚪', 'Unknown'))
            table.add_row(f"{icon} {level.title()}", str(count), impact)
        
        console.print(table)


def _show_detailed_issues(result):
    """Show detailed information about each issue"""
    
    console.print("\n📋 [bold]Detailed Issues:[/bold]")
    
    # Group issues by category
    by_category = {}
    for issue in result.issues:
        category = issue.category
        if category not in by_category:
            by_category[category] = []
        by_category[category].append(issue)
    
    for category, issues in by_category.items():
        console.print(f"\n[bold]{category.title()} Issues:[/bold]")
        
        for issue in issues:
            level_color = {
                ValidationLevel.CRITICAL: "red",
                ValidationLevel.ERROR: "orange3", 
                ValidationLevel.WARNING: "yellow",
                ValidationLevel.INFO: "blue"
            }.get(issue.level, "white")
            
            console.print(f"  [{level_color}]{issue.level.value.upper()}[/{level_color}]: {issue.message}")
            
            if issue.component:
                console.print(f"    📍 Component: {issue.component}")
            
            if issue.location:
                console.print(f"    📂 Location: {issue.location}")
            
            if issue.suggestion:
                console.print(f"    💡 Suggestion: {issue.suggestion}")
            
            if issue.code:
                console.print(f"    🔗 Code: {issue.code}")


def _show_recommendations(result, workflow_path: Path):
    """Show general recommendations based on validation results"""
    
    recommendations = []
    
    # Score-based recommendations
    if result.score < 50:
        recommendations.append("Consider reviewing and fixing critical issues before proceeding")
    elif result.score < 70:
        recommendations.append("Address validation warnings to improve workflow reliability")
    elif result.score < 90:
        recommendations.append("Minor improvements could enhance workflow quality")
    else:
        recommendations.append("Workflow configuration looks excellent!")
    
    # Specific recommendations based on issues
    has_safety = any('safety' in issue.category for issue in result.issues)
    if has_safety:
        recommendations.append("Review safety constraints to ensure secure execution")
    
    has_structure = any('structure' in issue.category for issue in result.issues)
    if has_structure:
        recommendations.append("Organize workflow files following recommended structure")
    
    # Check for README
    readme_exists = any((workflow_path / name).exists() for name in ['README.md', 'README.txt', 'README'])
    if not readme_exists:
        recommendations.append("Add a README.md file to document the workflow")
    
    if recommendations:
        console.print("\n💡 [bold]Recommendations:[/bold]")
        for rec in recommendations:
            console.print(f"  • {rec}")


if __name__ == "__main__":
    app()