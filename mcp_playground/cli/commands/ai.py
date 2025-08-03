"""AI integration commands for testing and configuration"""

import asyncio
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax

from mcp_playground.ai.config import AIConfigManager, get_ai_status
from mcp_playground.ai.models import ModelType
from mcp_playground.core.workflow import WorkflowEngine

app = typer.Typer()
console = Console()


@app.command()
def status():
    """Show AI configuration status and setup information"""
    
    console.print("🤖 [bold]AI Integration Status[/bold]")
    
    # Get AI status
    ai_status = get_ai_status()
    
    # Create status table
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Component", style="cyan")
    table.add_column("Status", justify="center")
    table.add_column("Details", style="dim")
    
    # AI enabled status
    enabled_status = "✅ Enabled" if ai_status['enabled'] else "❌ Disabled"
    table.add_row("AI Integration", enabled_status, "Core AI functionality")
    
    # Mock vs Real AI
    if ai_status['use_mock']:
        ai_type_status = "🎭 Mock"
        ai_type_details = "Safe testing mode (no API calls)"
    else:
        ai_type_status = "🚀 Real AI"
        ai_type_details = "Live API integration"
    table.add_row("AI Mode", ai_type_status, ai_type_details)
    
    # Model configuration
    model_count = ai_status['model_count']
    if model_count > 0:
        model_status = f"✅ {model_count} models"
        model_details = f"Default: {ai_status['default_model']}"
    else:
        model_status = "❌ No models"
        model_details = "API keys required"
    table.add_row("Models", model_status, model_details)
    
    # Available models
    if ai_status['available_models']:
        models_list = ", ".join(ai_status['available_models'])
        table.add_row("Available", "📋 Listed", models_list)
    
    console.print(table)
    
    # Show issues if any
    if ai_status['issues']:
        console.print("\n⚠️  [bold yellow]Configuration Issues:[/bold yellow]")
        for issue in ai_status['issues']:
            console.print(f"  • {issue}")
    
    # Show setup instructions if needed
    if ai_status['setup_required']:
        console.print("\n💡 [bold]Setup Required[/bold]")
        console.print("Run [cyan]mcp-playground ai setup[/cyan] for configuration instructions")
    
    if not ai_status['issues']:
        console.print("\n[green]✅ AI integration is properly configured![/green]")


@app.command()
def setup():
    """Show detailed AI setup instructions"""
    
    config_manager = AIConfigManager()
    instructions = config_manager.get_setup_instructions()
    
    # Display setup instructions
    syntax = Syntax(instructions, "bash", theme="monokai", line_numbers=False)
    console.print(Panel(
        syntax,
        title="🤖 AI Configuration Setup",
        border_style="blue",
        padding=(1, 2)
    ))


@app.command()
def test(
    workflow_path: Optional[Path] = typer.Argument(
        None, help="Path to workflow directory (default: current directory)"
    ),
    model: Optional[str] = typer.Option(
        None, "--model", "-m", help="Specific model to test (e.g., gpt-4, claude-3-sonnet)"
    ),
    mock: bool = typer.Option(
        False, "--mock", help="Force mock AI for testing"
    )
):
    """Test AI workflow generation"""
    
    # Set default workflow path
    if workflow_path is None:
        workflow_path = Path.cwd()
    
    console.print(f"🧪 Testing AI workflow generation in: [bold blue]{workflow_path}[/bold blue]")
    
    try:
        # Load workflow
        engine = WorkflowEngine(workflow_path)
        workflow = engine.load_workflow()
        
        console.print(f"📋 Loaded workflow: [bold]{workflow.name}[/bold]")
        
        # Create AI manager
        if mock:
            from mcp_playground.ai.models import MockAIModelManager
            ai_manager = MockAIModelManager()
            console.print("🎭 Using mock AI (safe test mode)")
        else:
            from mcp_playground.ai.config import create_default_ai_manager
            ai_manager = create_default_ai_manager()
            
            # Check if real AI is available
            available_models = ai_manager.get_available_models()
            if not available_models:
                console.print("⚠️  No real AI models available, falling back to mock")
                ai_manager = MockAIModelManager()
        
        # Set preferred model if specified
        preferred_model = None
        if model:
            try:
                preferred_model = ModelType(model)
            except ValueError:
                console.print(f"❌ Unknown model: {model}")
                console.print(f"Available models: {[m.value for m in ModelType]}")
                raise typer.Exit(1)
        
        # Create executor and test AI generation
        from mcp_playground.core.executor import SafeExecutor
        executor = SafeExecutor(workflow_path, ai_manager=ai_manager)
        
        # Get workflow metadata for context
        metadata = engine.get_workflow_metadata(workflow)
        
        console.print("\n🚀 Generating AI workflow...")
        
        with console.status("[bold green]Calling AI model..."):
            # Run async AI generation
            result = asyncio.run(executor.generate_ai_workflow(
                workflow=workflow,
                input_metadata=metadata["inputs"],
                user_description="Test AI workflow generation",
                preferred_model=preferred_model
            ))
        
        if result["success"]:
            console.print("\n[bold green]✅ AI workflow generation successful![/bold green]")
            
            # Show generation metadata
            ai_metadata = result.get("ai_response_metadata", {})
            if ai_metadata:
                console.print(f"\n📊 [bold]Generation Details:[/bold]")
                console.print(f"  • Model: {ai_metadata.get('model_used', 'Unknown')}")
                console.print(f"  • Tokens: {ai_metadata.get('tokens_used', 'Unknown')}")
                console.print(f"  • Cost: ${ai_metadata.get('cost_estimate', 0):.4f}")
                console.print(f"  • Time: {ai_metadata.get('generation_time', 0):.2f}s")
            
            # Show workflow summary
            parsed_workflow = result.get("parsed_workflow")
            if parsed_workflow:
                console.print(f"\n📋 [bold]Generated Workflow:[/bold]")
                console.print(f"  • Steps: {parsed_workflow.step_count}")
                console.print(f"  • Duration: {parsed_workflow.estimated_duration}")
                
                # Show first few steps
                console.print(f"\n🔧 [bold]Sample Steps:[/bold]")
                for i, step in enumerate(parsed_workflow.workflow_steps[:3]):
                    console.print(f"  {step.get('step', i+1)}. {step.get('name', 'Unnamed')}")
                    console.print(f"     Command: [cyan]{step.get('command', 'No command')}[/cyan]")
                
                if len(parsed_workflow.workflow_steps) > 3:
                    console.print(f"     ... and {len(parsed_workflow.workflow_steps) - 3} more steps")
            
            # Show validation results
            validation_result = result.get("validation_result")
            if validation_result:
                score = validation_result.score
                if score >= 90:
                    score_color = "green"
                elif score >= 70:
                    score_color = "yellow"
                else:
                    score_color = "red"
                
                console.print(f"\n🛡️  [bold]Safety Score:[/bold] [{score_color}]{score:.1f}/100[/{score_color}]")
                
                if validation_result.issues:
                    console.print(f"  Issues found: {len(validation_result.issues)}")
            
            # Show log files
            logs = result.get("logs", {})
            if logs:
                console.print(f"\n📁 [bold]Generated Files:[/bold]")
                for log_type, log_path in logs.items():
                    console.print(f"  • {log_type}: {log_path}")
        
        else:
            console.print("\n[bold red]❌ AI workflow generation failed[/bold red]")
            console.print(f"Error: {result.get('error', 'Unknown error')}")
            
            if result.get('model_used'):
                console.print(f"Model attempted: {result['model_used']}")
            
            if result.get('generation_time'):
                console.print(f"Time elapsed: {result['generation_time']:.2f}s")
            
            raise typer.Exit(1)
    
    except FileNotFoundError:
        console.print("❌ Workflow not found. Use 'mcp-playground init' to create one.")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"❌ Test failed: {e}")
        raise typer.Exit(1)


@app.command()
def models():
    """List available AI models and their status"""
    
    console.print("🤖 [bold]Available AI Models[/bold]")
    
    # Create AI manager to check availability
    from mcp_playground.ai.config import create_default_ai_manager
    ai_manager = create_default_ai_manager()
    
    # Get model information
    model_info = ai_manager.get_model_info()
    
    # Create models table
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Model", style="cyan")
    table.add_column("Provider", style="yellow")
    table.add_column("Status", justify="center")
    table.add_column("Use Case", style="dim")
    
    # Define model information
    model_details = {
        ModelType.GPT_4: ("OpenAI", "Highest quality, best reasoning"),
        ModelType.GPT_4_TURBO: ("OpenAI", "Fast GPT-4, good performance"),
        ModelType.GPT_35_TURBO: ("OpenAI", "Fast and cost-effective"),
        ModelType.CLAUDE_3_OPUS: ("Anthropic", "Highest quality, creative"),
        ModelType.CLAUDE_3_SONNET: ("Anthropic", "Balanced performance"),
        ModelType.CLAUDE_3_HAIKU: ("Anthropic", "Fast and efficient"),
    }
    
    available_models = model_info.get("available_models", [])
    
    for model_type in ModelType:
        provider, use_case = model_details.get(model_type, ("Unknown", "General purpose"))
        
        if model_type.value in available_models:
            status = "✅ Available"
        elif model_type.value.startswith('gpt') and model_info.get("openai_available"):
            status = "🔑 API Key Needed"
        elif model_type.value.startswith('claude') and model_info.get("anthropic_available"):
            status = "🔑 API Key Needed"
        else:
            status = "❌ Not Configured"
        
        table.add_row(model_type.value, provider, status, use_case)
    
    console.print(table)
    
    # Show summary
    total_available = len(available_models)
    console.print(f"\n📊 [bold]Summary:[/bold] {total_available} models available")
    
    if total_available == 0:
        console.print("💡 Run [cyan]mcp-playground ai setup[/cyan] to configure API keys")


if __name__ == "__main__":
    app()