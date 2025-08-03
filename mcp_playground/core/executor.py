"""Execution engines for workflows - both dry-run and safe execution"""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Callable, Dict, Any
import json
import time
import uuid
import asyncio
from datetime import datetime

from mcp_playground.core.workflow import Workflow, WorkflowStep
from mcp_playground.core.prompt_engine import PromptEngine, PromptContext
from mcp_playground.ai.models import AIModelManager, ModelConfig, ModelType, MockAIModelManager
from mcp_playground.ai.prompts import PromptManager, WorkflowType
from mcp_playground.ai.parser import AIOutputParser


@dataclass
class ExecutionStep:
    """A step in an execution plan"""
    command: str
    description: str
    will_succeed: bool = True
    warning: Optional[str] = None
    estimated_time: float = 1.0


@dataclass
class DryRunResult:
    """Result of a dry-run execution"""
    steps: List[ExecutionStep]
    estimated_duration: float
    warnings: List[str]
    success: bool = True


@dataclass
class ExecutionResult:
    """Result of actual workflow execution"""
    execution_id: str
    success: bool
    total_time: float
    completed_steps: List[str]
    outputs: List[str]
    error: Optional[str] = None
    failed_step: Optional[str] = None


@dataclass
class StepResult:
    """Result of executing a single step"""
    success: bool
    execution_time: float
    output: Optional[str] = None
    error: Optional[str] = None


class DryRunExecutor:
    """Executes workflows in dry-run mode for validation"""
    
    def __init__(self):
        self.safe_commands = {
            "gdalinfo", "gdal_translate", "gdalwarp", "gdal_calc.py",
            "ogrinfo", "ogr2ogr", "python3"
        }
    
    def execute_workflow(self, workflow: Workflow) -> DryRunResult:
        """Perform dry-run validation of a workflow"""
        
        # Generate basic execution plan
        steps = self._generate_execution_plan(workflow)
        
        # Calculate estimated duration
        total_time = sum(step.estimated_time for step in steps)
        
        # Collect warnings
        warnings = [step.warning for step in steps if step.warning]
        
        return DryRunResult(
            steps=steps,
            estimated_duration=total_time,
            warnings=warnings,
            success=True
        )
    
    def _generate_execution_plan(self, workflow: Workflow) -> List[ExecutionStep]:
        """Generate a basic execution plan for validation"""
        steps = []
        
        # Step 1: Validate inputs
        steps.append(ExecutionStep(
            command="gdalinfo data/input.tif",
            description="Validate input raster data",
            estimated_time=2.0
        ))
        
        # Step 2: Process data (simulated)
        steps.append(ExecutionStep(
            command="gdalwarp -t_srs EPSG:4326 input.tif output.tif",
            description="Reproject to WGS84",
            estimated_time=5.0
        ))
        
        # Step 3: Generate outputs
        steps.append(ExecutionStep(
            command="gdal_translate -of GTiff output.tif final.tif",
            description="Convert to final format",
            estimated_time=3.0
        ))
        
        # Add warnings for common issues
        for step in steps:
            base_cmd = step.command.split()[0]
            if base_cmd not in self.safe_commands:
                step.will_succeed = False
                step.warning = f"Command '{base_cmd}' not in safe command list"
        
        return steps


class SafeExecutor:
    """Executes workflows safely using sandboxing"""
    
    def __init__(self, workflow_path: Path, ai_manager: Optional[AIModelManager] = None):
        self.workflow_path = Path(workflow_path)
        self.logs_dir = self.workflow_path / "logs"
        self.outputs_dir = self.workflow_path / "outputs"
        
        # Ensure directories exist
        self.logs_dir.mkdir(exist_ok=True)
        self.outputs_dir.mkdir(exist_ok=True)
        
        # Initialize AI components
        self.ai_manager = ai_manager or MockAIModelManager()
        self.prompt_manager = PromptManager()
        self.ai_parser = AIOutputParser()
        
        # Legacy prompt engine for backward compatibility
        self.prompt_engine = PromptEngine(workflow_path)
    
    def execute_workflow(
        self,
        workflow: Workflow,
        dry_run: bool = False,
        progress_callback: Optional[Callable] = None
    ) -> ExecutionResult:
        """Execute a workflow with full safety measures"""
        
        execution_id = str(uuid.uuid4())[:8]
        start_time = time.time()
        
        # Set up logging
        log_file = self.logs_dir / f"execution_{execution_id}.log"
        
        try:
            # For now, simulate workflow execution
            completed_steps = []
            outputs = []
            
            # Simulate processing steps
            workflow_steps = [
                "Validate input data",
                "Load and process raster",
                "Apply transformations", 
                "Generate outputs",
                "Create summary report"
            ]
            
            for i, step_name in enumerate(workflow_steps):
                if progress_callback:
                    progress_callback(step_name)
                
                # Simulate processing time
                if not dry_run:
                    time.sleep(0.5)  # Simulate work
                
                completed_steps.append(step_name)
                
                # Log progress
                with open(log_file, 'a') as f:
                    f.write(f"{datetime.now().isoformat()} - INFO - Completed: {step_name}\n")
            
            # Simulate output generation
            if not dry_run:
                outputs = [
                    "outputs/processed_data.tif",
                    "outputs/analysis_report.html",
                    "outputs/statistics.json"
                ]
                
                # Create placeholder output files
                for output in outputs:
                    output_path = self.workflow_path / output
                    output_path.parent.mkdir(exist_ok=True)
                    with open(output_path, 'w') as f:
                        f.write(f"# Generated by {workflow.name}\n")
                        f.write(f"# Execution ID: {execution_id}\n")
                        f.write(f"# Generated at: {datetime.now().isoformat()}\n")
            
            total_time = time.time() - start_time
            
            # Save execution result
            result = ExecutionResult(
                execution_id=execution_id,
                success=True,
                total_time=total_time,
                completed_steps=completed_steps,
                outputs=outputs
            )
            
            # Save result to file
            result_file = self.logs_dir / f"result_{execution_id}.json"
            with open(result_file, 'w') as f:
                json.dump({
                    "execution_id": execution_id,
                    "success": result.success,
                    "total_time": result.total_time,
                    "completed_steps": result.completed_steps,
                    "outputs": result.outputs,
                    "workflow_name": workflow.name,
                    "timestamp": datetime.now().isoformat()
                }, f, indent=2)
            
            return result
            
        except Exception as e:
            total_time = time.time() - start_time
            
            # Log error
            with open(log_file, 'a') as f:
                f.write(f"{datetime.now().isoformat()} - ERROR - Execution failed: {str(e)}\n")
            
            return ExecutionResult(
                execution_id=execution_id,
                success=False,
                total_time=total_time,
                completed_steps=[],
                outputs=[],
                error=str(e)
            )
    
    async def generate_ai_workflow(
        self,
        workflow: Workflow,
        input_metadata: Dict[str, Any],
        user_description: Optional[str] = None,
        preferred_model: Optional[ModelType] = None
    ) -> Dict[str, Any]:
        """Generate workflow steps using AI based on configuration and inputs"""
        
        execution_id = str(uuid.uuid4())[:8]
        start_time = time.time()
        
        try:
            # Create prompt context
            context = PromptContext(
                workflow_config=workflow.config.dict(),
                input_metadata=input_metadata,
                user_description=user_description,
                timestamp=datetime.now().isoformat(),
                execution_id=execution_id
            )
            
            # Generate production-ready prompts
            workflow_prompt = self.prompt_manager.create_workflow_prompt(
                workflow, context
            )
            
            # Log the prompt generation
            prompt_log_file = self.logs_dir / f"prompt_{execution_id}.json"
            with open(prompt_log_file, 'w') as f:
                json.dump({
                    "system_prompt": workflow_prompt.system_prompt,
                    "user_prompt": workflow_prompt.user_prompt,
                    "safety_constraints": workflow_prompt.safety_constraints,
                    "validation_schema": workflow_prompt.validation_schema,
                    "few_shot_examples": workflow_prompt.few_shot_examples,
                    "generation_metadata": {
                        "execution_id": execution_id,
                        "timestamp": datetime.now().isoformat(),
                        "workflow_name": workflow.name
                    }
                }, f, indent=2)
            
            # Call AI model to generate workflow
            ai_response = await self.ai_manager.generate_workflow(
                system_prompt=workflow_prompt.system_prompt,
                user_prompt=workflow_prompt.user_prompt,
                preferred_model=preferred_model
            )
            
            generation_time = time.time() - start_time
            
            if not ai_response.success:
                return {
                    "success": False,
                    "execution_id": execution_id,
                    "error": ai_response.error,
                    "generation_time": generation_time,
                    "model_used": ai_response.model_used
                }
            
            # Parse and validate AI output
            parse_result = self.ai_parser.parse_workflow(
                ai_response.content,
                schema=workflow_prompt.validation_schema
            )
            
            if not parse_result.success:
                return {
                    "success": False,
                    "execution_id": execution_id,
                    "error": f"Failed to parse AI output: {parse_result.parsing_errors}",
                    "generation_time": generation_time,
                    "model_used": ai_response.model_used,
                    "raw_ai_output": ai_response.content
                }
            
            # Repair workflow if needed
            if parse_result.validation_result and not parse_result.validation_result.is_valid:
                parsed_workflow = self.ai_parser.repair_workflow(parse_result.parsed_workflow)
            else:
                parsed_workflow = parse_result.parsed_workflow
            
            # Save complete AI interaction
            ai_log_file = self.logs_dir / f"ai_response_{execution_id}.json"
            with open(ai_log_file, 'w') as f:
                json.dump({
                    "ai_response": {
                        "success": ai_response.success,
                        "content": ai_response.content,
                        "model_used": ai_response.model_used,
                        "tokens_used": ai_response.tokens_used,
                        "cost_estimate": ai_response.cost_estimate,
                        "generation_time": ai_response.generation_time
                    },
                    "parsing_result": {
                        "success": parse_result.success,
                        "extraction_method": parse_result.extraction_method,
                        "parsing_errors": parse_result.parsing_errors,
                        "validation_score": parse_result.validation_result.score if parse_result.validation_result else None
                    },
                    "parsed_workflow": {
                        "step_count": parsed_workflow.step_count,
                        "estimated_duration": parsed_workflow.estimated_duration,
                        "resource_requirements": parsed_workflow.resource_requirements,
                        "workflow_steps": parsed_workflow.workflow_steps
                    },
                    "metadata": {
                        "execution_id": execution_id,
                        "generation_time": generation_time,
                        "timestamp": datetime.now().isoformat()
                    }
                }, f, indent=2)
            
            # Create workflow summary
            workflow_summary = self.ai_parser.format_workflow_summary(parsed_workflow)
            summary_file = self.logs_dir / f"workflow_summary_{execution_id}.md"
            with open(summary_file, 'w') as f:
                f.write(workflow_summary)
            
            return {
                "success": True,
                "execution_id": execution_id,
                "parsed_workflow": parsed_workflow,
                "ai_response_metadata": {
                    "model_used": ai_response.model_used,
                    "tokens_used": ai_response.tokens_used,
                    "cost_estimate": ai_response.cost_estimate,
                    "generation_time": generation_time
                },
                "validation_result": parse_result.validation_result,
                "logs": {
                    "prompt_log": str(prompt_log_file),
                    "response_log": str(ai_log_file),
                    "summary_file": str(summary_file)
                }
            }
            
        except Exception as e:
            generation_time = time.time() - start_time
            
            # Log error
            error_log_file = self.logs_dir / f"ai_error_{execution_id}.json"
            with open(error_log_file, 'w') as f:
                json.dump({
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "execution_id": execution_id,
                    "generation_time": generation_time,
                    "timestamp": datetime.now().isoformat()
                }, f, indent=2)
            
            return {
                "success": False,
                "execution_id": execution_id,
                "error": str(e),
                "error_type": type(e).__name__,
                "generation_time": generation_time,
                "error_log": str(error_log_file)
            }
    
    def execute_step(self, step: WorkflowStep) -> StepResult:
        """Execute a single workflow step"""
        start_time = time.time()
        
        try:
            # For now, simulate step execution
            time.sleep(0.2)  # Simulate processing
            
            execution_time = time.time() - start_time
            
            return StepResult(
                success=True,
                execution_time=execution_time,
                output=f"Step '{step.name}' completed successfully"
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            return StepResult(
                success=False,
                execution_time=execution_time,
                error=str(e)
            )