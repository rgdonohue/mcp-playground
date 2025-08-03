"""Workflow template management system"""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional
import yaml
import shutil


@dataclass
class WorkflowTemplate:
    """A workflow template definition"""
    name: str
    description: str
    category: str
    files: Dict[str, str]  # filename -> content
    sample_data: Optional[Dict[str, str]] = None  # filename -> content


class TemplateManager:
    """Manages workflow templates and creation"""
    
    def __init__(self):
        self.templates = self._load_builtin_templates()
    
    def _load_builtin_templates(self) -> List[WorkflowTemplate]:
        """Load built-in workflow templates"""
        return [
            WorkflowTemplate(
                name="basic",
                description="Basic geospatial analysis workflow",
                category="general",
                files={
                    "config.yaml": self._get_basic_config(),
                    "prompt.yaml": self._get_basic_prompt(),
                    "README.md": self._get_basic_readme()
                }
            ),
            WorkflowTemplate(
                name="raster-analysis",
                description="Raster data processing and analysis",
                category="raster",
                files={
                    "config.yaml": self._get_raster_config(),
                    "prompt.yaml": self._get_raster_prompt(),
                    "README.md": self._get_raster_readme()
                }
            ),
            WorkflowTemplate(
                name="vector-processing",
                description="Vector data operations and analysis",
                category="vector",
                files={
                    "config.yaml": self._get_vector_config(),
                    "prompt.yaml": self._get_vector_prompt(),
                    "README.md": self._get_vector_readme()
                }
            )
        ]
    
    def list_templates(self) -> List[WorkflowTemplate]:
        """Get list of available templates"""
        return self.templates
    
    def get_template(self, name: str) -> Optional[WorkflowTemplate]:
        """Get a specific template by name"""
        for template in self.templates:
            if template.name == name:
                return template
        return None
    
    def create_workflow(self, workflow_name: str, template_name: str, directory: Path):
        """Create a new workflow from a template"""
        template = self.get_template(template_name)
        if template is None:
            raise ValueError(f"Template '{template_name}' not found")
        
        # Create directory structure
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "data").mkdir(exist_ok=True)
        (directory / "outputs").mkdir(exist_ok=True)
        (directory / "logs").mkdir(exist_ok=True)
        
        # Create files from template
        for filename, content in template.files.items():
            file_path = directory / filename
            
            # Replace template variables
            content = content.replace("{{workflow_name}}", workflow_name)
            content = content.replace("{{template_name}}", template_name)
            content = content.replace("{{description}}", template.description)
            
            with open(file_path, 'w') as f:
                f.write(content)
        
        # Create sample data if provided
        if template.sample_data:
            for filename, content in template.sample_data.items():
                file_path = directory / "data" / filename
                with open(file_path, 'w') as f:
                    f.write(content)
    
    def _get_basic_config(self) -> str:
        return """# MCP Playground Workflow Configuration
workflow: {{workflow_name}}
version: "1.0"
description: "{{description}}"

# Input data configuration
inputs:
  # Add your input files here
  # Example:
  # dem_path: "./data/elevation.tif"
  # vector_path: "./data/boundaries.shp"

# Processing parameters
parameters:
  # Add workflow-specific parameters here
  # Example:
  # buffer_distance: 100
  # output_format: "geojson"

# Output configuration
outputs:
  # Specify expected outputs
  # Example:
  # result: "./outputs/result.geojson"
  # report: "./outputs/analysis_report.html"

# AI model configuration
ai:
  model: "gpt-4"
  temperature: 0.1
  max_tokens: 2000
"""
    
    def _get_basic_prompt(self) -> str:
        return """# AI Prompt Template for {{workflow_name}}

system_prompt: |
  You are a geospatial analysis expert. Help create processing workflows
  using standard geospatial tools like GDAL, OGR, and Python libraries.
  
  Always provide safe, well-documented commands that can be executed
  in a sandboxed environment.

# Context injection variables
context_injection:
  - workflow_config: "{{ config }}"
  - input_data: "{{ input_files }}"
  - user_goal: "{{ user_description }}"

# Safety constraints
safety:
  allowed_commands:
    - gdal*
    - ogr*
    - python3
  forbidden_patterns:
    - "rm -rf"
    - "sudo"
    - "wget"
    - "curl"

# Expected output format
output_format: |
  Provide a step-by-step workflow as a JSON array:
  [
    {
      "step": 1,
      "description": "Load and validate input data",
      "command": "gdalinfo input.tif",
      "expected_output": "Raster information"
    }
  ]
"""
    
    def _get_basic_readme(self) -> str:
        return """# {{workflow_name}}

{{description}}

## Overview

This workflow was created from the `{{template_name}}` template.

## Files

- `config.yaml` - Workflow configuration and parameters
- `prompt.yaml` - AI prompt template for workflow generation
- `data/` - Input data directory
- `outputs/` - Generated outputs directory
- `logs/` - Execution logs

## Usage

1. **Configure the workflow:**
   ```bash
   # Edit config.yaml with your specific parameters
   vim config.yaml
   ```

2. **Test the workflow:**
   ```bash
   mcp-playground test
   ```

3. **Run the workflow:**
   ```bash
   mcp-playground run
   ```

4. **View results:**
   ```bash
   ls outputs/
   mcp-playground logs list
   ```

## Customization

### Input Data
Place your input files in the `data/` directory and update the `inputs` section in `config.yaml`.

### Parameters
Modify the `parameters` section in `config.yaml` to adjust processing options.

### AI Instructions
Edit `prompt.yaml` to customize how the AI generates your workflow steps.

## Troubleshooting

- Check logs: `mcp-playground logs show <execution-id>`
- Validate config: `mcp-playground test config`
- System status: `mcp-playground status system`

For more information, see the [MCP Playground documentation](README.md).
"""
    
    def _get_raster_config(self) -> str:
        return """# Raster Analysis Workflow
workflow: {{workflow_name}}
version: "1.0"
description: "Raster data processing and analysis workflow"

inputs:
  raster_path: "./data/raster.tif"
  # mask_path: "./data/mask.shp"  # Optional

parameters:
  # Coordinate system
  target_crs: "EPSG:4326"
  
  # Processing options
  resampling_method: "bilinear"
  nodata_value: -9999
  
  # Analysis parameters
  statistics: true
  histogram: true
  
  # Output format
  output_format: "GTiff"
  compression: "LZW"

outputs:
  processed_raster: "./outputs/processed.tif"
  statistics: "./outputs/statistics.json"
  report: "./outputs/analysis_report.html"

ai:
  model: "gpt-4"
  temperature: 0.1
"""
    
    def _get_raster_prompt(self) -> str:
        return """# Raster Analysis AI Prompt

system_prompt: |
  You are a raster analysis expert specializing in GDAL and geospatial 
  data processing. Create workflows for raster data analysis including:
  
  - Data validation and quality checks
  - Coordinate system transformations
  - Resampling and interpolation
  - Statistical analysis
  - Format conversions
  
  Use GDAL command-line tools and provide clear, safe commands.

context_injection:
  - raster_info: "{{ raster_metadata }}"
  - processing_params: "{{ parameters }}"
  - target_outputs: "{{ outputs }}"

safety:
  allowed_commands:
    - gdalinfo
    - gdal_translate
    - gdalwarp
    - gdal_calc.py
    - gdaldem
    - gdal_merge.py
    - gdalbuildvrt
  
output_format: |
  Generate a workflow with these steps:
  1. Validate input raster
  2. Check coordinate system
  3. Apply transformations as needed
  4. Generate statistics
  5. Create output files
"""
    
    def _get_raster_readme(self) -> str:
        return """# {{workflow_name}} - Raster Analysis

Comprehensive raster data processing and analysis workflow.

## Features

- Raster validation and quality assessment
- Coordinate system transformations
- Statistical analysis and reporting
- Multiple output format support
- Automated processing pipeline

## Input Requirements

Place your raster file in `data/raster.tif` or update the path in `config.yaml`.

Supported formats:
- GeoTIFF (.tif, .tiff)
- NetCDF (.nc)
- HDF (.hdf, .h5)
- And other GDAL-supported formats

## Configuration

Key parameters in `config.yaml`:

- `target_crs`: Output coordinate system
- `resampling_method`: Interpolation method for reprojection
- `nodata_value`: Value representing missing data
- `statistics`: Generate statistical summary
- `output_format`: Output raster format

## Outputs

- `processed.tif`: Processed raster data
- `statistics.json`: Statistical summary
- `analysis_report.html`: Comprehensive report

## Advanced Usage

For custom analysis, modify the prompt template in `prompt.yaml` to include:
- Specific GDAL operations
- Custom calculations
- Additional quality checks
- Domain-specific processing
"""
    
    def _get_vector_config(self) -> str:
        return """# Vector Processing Workflow
workflow: {{workflow_name}}
version: "1.0"
description: "Vector data operations and analysis workflow"

inputs:
  vector_path: "./data/vector.shp"
  # reference_data: "./data/reference.geojson"  # Optional

parameters:
  # Coordinate system
  target_crs: "EPSG:4326"
  
  # Processing options
  buffer_distance: 100  # meters
  simplify_tolerance: 0.001
  
  # Analysis parameters
  calculate_area: true
  calculate_length: true
  
  # Output format
  output_format: "geojson"
  precision: 6

outputs:
  processed_vector: "./outputs/processed.geojson"
  statistics: "./outputs/vector_stats.json"
  report: "./outputs/vector_report.html"

ai:
  model: "gpt-4"
  temperature: 0.1
"""
    
    def _get_vector_prompt(self) -> str:
        return """# Vector Processing AI Prompt

system_prompt: |
  You are a vector data analysis expert specializing in OGR and 
  geospatial vector operations. Create workflows for:
  
  - Vector data validation and cleaning
  - Coordinate transformations
  - Geometric operations (buffer, intersection, union)
  - Attribute analysis and calculations
  - Format conversions
  
  Use OGR command-line tools and provide safe, efficient commands.

context_injection:
  - vector_info: "{{ vector_metadata }}"
  - processing_params: "{{ parameters }}"
  - target_outputs: "{{ outputs }}"

safety:
  allowed_commands:
    - ogrinfo
    - ogr2ogr
    - ogrmerge.py
    - python3
  
output_format: |
  Generate a workflow with these operations:
  1. Validate input vector data
  2. Check geometry and attributes
  3. Apply transformations
  4. Perform geometric operations
  5. Calculate statistics
  6. Export results
"""
    
    def _get_vector_readme(self) -> str:
        return """# {{workflow_name}} - Vector Processing

Comprehensive vector data operations and analysis workflow.

## Features

- Vector data validation and quality checks
- Coordinate system transformations
- Geometric operations (buffer, simplify, etc.)
- Attribute analysis and calculations
- Multiple output format support

## Input Requirements

Place your vector file in `data/vector.shp` or update the path in `config.yaml`.

Supported formats:
- Shapefile (.shp)
- GeoJSON (.geojson)
- KML (.kml)
- GeoPackage (.gpkg)
- And other OGR-supported formats

## Configuration

Key parameters in `config.yaml`:

- `target_crs`: Output coordinate system
- `buffer_distance`: Buffer distance for geometric operations
- `simplify_tolerance`: Tolerance for geometry simplification
- `output_format`: Output vector format

## Outputs

- `processed.geojson`: Processed vector data
- `vector_stats.json`: Statistical summary
- `vector_report.html`: Analysis report

## Common Operations

This template supports:
- Coordinate transformations
- Buffering and geometry operations
- Attribute calculations
- Data validation and cleaning
- Format conversions
"""