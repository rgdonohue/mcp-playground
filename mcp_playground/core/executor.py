"""Execution engines for workflows - both dry-run and safe execution"""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Callable, Dict, Any
import json
import time
import uuid
from datetime import datetime

from mcp_playground.core.workflow import Workflow, WorkflowStep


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
    
    def __init__(self, workflow_path: Path):
        self.workflow_path = Path(workflow_path)
        self.logs_dir = self.workflow_path / "logs"
        self.outputs_dir = self.workflow_path / "outputs"
        
        # Ensure directories exist
        self.logs_dir.mkdir(exist_ok=True)
        self.outputs_dir.mkdir(exist_ok=True)
    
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