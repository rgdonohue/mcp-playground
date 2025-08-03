"""Workflow engine for loading, validating, and managing workflows"""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Any
import yaml
from pydantic import BaseModel, ValidationError


@dataclass
class WorkflowStep:
    """A single step in a workflow"""
    name: str
    description: str
    command: str
    expected_output: Optional[str] = None
    depends_on: List[str] = None


@dataclass
class ValidationResult:
    """Result of workflow validation"""
    is_valid: bool
    error: Optional[str] = None
    warnings: List[str] = None


class WorkflowConfig(BaseModel):
    """Pydantic model for workflow configuration validation"""
    workflow: str
    version: str
    description: Optional[str] = None
    inputs: Dict[str, Any] = {}
    parameters: Dict[str, Any] = {}
    outputs: Dict[str, Any] = {}
    ai: Dict[str, Any] = {"model": "gpt-4", "temperature": 0.1}


class PromptConfig(BaseModel):
    """Pydantic model for prompt configuration validation"""
    system_prompt: str
    context_injection: Optional[List[Dict[str, str]]] = []
    safety: Optional[Dict[str, Any]] = {}
    output_format: Optional[str] = None


@dataclass
class Workflow:
    """Complete workflow definition"""
    name: str
    version: str
    description: str
    config: WorkflowConfig
    prompt: PromptConfig
    steps: List[WorkflowStep] = None
    
    @property
    def inputs(self) -> Dict[str, Any]:
        return self.config.inputs
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return self.config.parameters
    
    @property
    def outputs(self) -> Dict[str, Any]:
        return self.config.outputs


class WorkflowEngine:
    """Main engine for workflow management"""
    
    def __init__(self, workflow_path: Path):
        self.workflow_path = Path(workflow_path)
        self.config_file = self.workflow_path / "config.yaml"
        self.prompt_file = self.workflow_path / "prompt.yaml"
    
    def load_workflow(self, config_file: Optional[str] = None) -> Workflow:
        """Load a workflow from configuration files"""
        
        # Use custom config file if provided
        if config_file:
            config_path = self.workflow_path / config_file
        else:
            config_path = self.config_file
        
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        if not self.prompt_file.exists():
            raise FileNotFoundError(f"Prompt file not found: {self.prompt_file}")
        
        # Load configuration
        with open(config_path, 'r') as f:
            config_data = yaml.safe_load(f)
        
        # Load prompt template
        with open(self.prompt_file, 'r') as f:
            prompt_data = yaml.safe_load(f)
        
        try:
            # Validate configurations
            config = WorkflowConfig(**config_data)
            prompt = PromptConfig(**prompt_data)
            
            # Create workflow object
            workflow = Workflow(
                name=config.workflow,
                version=config.version,
                description=config.description or "No description provided",
                config=config,
                prompt=prompt
            )
            
            return workflow
            
        except ValidationError as e:
            raise ValueError(f"Configuration validation failed: {e}")
    
    def validate_workflow(self, workflow: Workflow) -> ValidationResult:
        """Validate a workflow configuration"""
        warnings = []
        
        try:
            # Check input files exist
            for input_name, input_path in workflow.inputs.items():
                if isinstance(input_path, str) and input_path.startswith("./"):
                    full_path = self.workflow_path / input_path[2:]
                    if not full_path.exists():
                        warnings.append(f"Input file not found: {input_path}")
            
            # Check output directory exists
            output_dir = self.workflow_path / "outputs"
            if not output_dir.exists():
                output_dir.mkdir(parents=True, exist_ok=True)
                warnings.append("Created missing outputs directory")
            
            # Check logs directory exists
            logs_dir = self.workflow_path / "logs"
            if not logs_dir.exists():
                logs_dir.mkdir(parents=True, exist_ok=True)
                warnings.append("Created missing logs directory")
            
            # Validate AI configuration
            ai_config = workflow.config.ai
            if "model" not in ai_config:
                warnings.append("AI model not specified, using default")
            
            # Check for required safety settings
            if not workflow.prompt.safety:
                warnings.append("No safety constraints defined in prompt")
            
            return ValidationResult(
                is_valid=True,
                warnings=warnings
            )
            
        except Exception as e:
            return ValidationResult(
                is_valid=False,
                error=str(e),
                warnings=warnings
            )
    
    def get_workflow_metadata(self, workflow: Workflow) -> Dict[str, Any]:
        """Get metadata about input files and workflow context"""
        metadata = {
            "workflow": {
                "name": workflow.name,
                "version": workflow.version,
                "description": workflow.description
            },
            "inputs": {},
            "parameters": workflow.parameters,
            "timestamp": None
        }
        
        # Analyze input files
        for input_name, input_path in workflow.inputs.items():
            if isinstance(input_path, str) and input_path.startswith("./"):
                full_path = self.workflow_path / input_path[2:]
                if full_path.exists():
                    # Get basic file info
                    file_info = {
                        "path": str(full_path),
                        "size": full_path.stat().st_size,
                        "exists": True
                    }
                    
                    # Try to get geospatial metadata
                    try:
                        if full_path.suffix.lower() in ['.tif', '.tiff']:
                            file_info.update(self._get_raster_info(full_path))
                        elif full_path.suffix.lower() in ['.shp', '.geojson', '.gpkg']:
                            file_info.update(self._get_vector_info(full_path))
                    except Exception:
                        # If we can't get geo info, that's okay
                        pass
                    
                    metadata["inputs"][input_name] = file_info
                else:
                    metadata["inputs"][input_name] = {
                        "path": str(full_path),
                        "exists": False
                    }
        
        return metadata
    
    def _get_raster_info(self, file_path: Path) -> Dict[str, Any]:
        """Get basic raster information using GDAL if available"""
        try:
            from osgeo import gdal
            dataset = gdal.Open(str(file_path))
            if dataset:
                return {
                    "type": "raster",
                    "width": dataset.RasterXSize,
                    "height": dataset.RasterYSize,
                    "bands": dataset.RasterCount,
                    "projection": dataset.GetProjection(),
                    "geotransform": dataset.GetGeoTransform()
                }
        except ImportError:
            pass
        
        return {"type": "raster", "gdal_available": False}
    
    def _get_vector_info(self, file_path: Path) -> Dict[str, Any]:
        """Get basic vector information using OGR if available"""
        try:
            from osgeo import ogr
            dataset = ogr.Open(str(file_path))
            if dataset:
                layer = dataset.GetLayer(0)
                return {
                    "type": "vector",
                    "feature_count": layer.GetFeatureCount(),
                    "geometry_type": layer.GetGeomType(),
                    "spatial_ref": str(layer.GetSpatialRef()) if layer.GetSpatialRef() else None
                }
        except ImportError:
            pass
        
        return {"type": "vector", "ogr_available": False}