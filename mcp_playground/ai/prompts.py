"""Production-ready prompt engineering for geospatial workflows"""

import json
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from enum import Enum

from mcp_playground.core.workflow import Workflow
from mcp_playground.core.prompt_engine import PromptContext, GeneratedPrompt


class WorkflowType(Enum):
    """Types of geospatial workflows"""
    WATERSHED_ANALYSIS = "watershed_analysis"
    RASTER_PROCESSING = "raster_processing"
    VECTOR_ANALYSIS = "vector_analysis"
    TERRAIN_ANALYSIS = "terrain_analysis"
    CLASSIFICATION = "classification"
    CHANGE_DETECTION = "change_detection"
    GENERIC = "generic"


@dataclass
class WorkflowPrompt:
    """Complete prompt package for AI workflow generation"""
    system_prompt: str
    user_prompt: str
    few_shot_examples: List[Dict[str, Any]]
    validation_schema: Dict[str, Any]
    safety_constraints: Dict[str, Any]


class PromptManager:
    """Manages production-ready prompts for different workflow types"""
    
    def __init__(self):
        self.base_system_prompt = self._get_base_system_prompt()
        self.few_shot_examples = self._load_few_shot_examples()
        self.validation_schemas = self._load_validation_schemas()
    
    def create_workflow_prompt(
        self,
        workflow: Workflow,
        context: PromptContext,
        workflow_type: Optional[WorkflowType] = None
    ) -> WorkflowPrompt:
        """Create a complete prompt for workflow generation"""
        
        # Determine workflow type if not provided
        if workflow_type is None:
            workflow_type = self._infer_workflow_type(workflow, context)
        
        # Build system prompt
        system_prompt = self._build_system_prompt(workflow_type, workflow, context)
        
        # Build user prompt
        user_prompt = self._build_user_prompt(workflow, context)
        
        # Get relevant examples
        examples = self._get_relevant_examples(workflow_type)
        
        # Get validation schema
        schema = self._get_validation_schema(workflow_type)
        
        # Get safety constraints
        safety = workflow.prompt.safety if workflow.prompt.safety else self._get_default_safety()
        
        return WorkflowPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            few_shot_examples=examples,
            validation_schema=schema,
            safety_constraints=safety
        )
    
    def _get_base_system_prompt(self) -> str:
        """Get the base system prompt template"""
        return """You are an expert geospatial analyst and workflow architect specializing in automated geospatial data processing. Your expertise includes:

• **Geospatial Tools**: GDAL/OGR, TauDEM, GRASS GIS, Python geospatial libraries
• **Data Formats**: GeoTIFF, Shapefile, GeoJSON, NetCDF, HDF5, Cloud Optimized GeoTIFF
• **Coordinate Systems**: Projections, transformations, and spatial reference systems
• **Analysis Types**: Raster processing, vector analysis, terrain modeling, hydrological analysis
• **Best Practices**: Data validation, error handling, performance optimization

**Your Task**: Generate safe, executable workflows for geospatial analysis based on user requirements.

**Critical Requirements**:
1. **Safety First**: Only use approved commands and safe file operations
2. **Validate Everything**: Include comprehensive input validation and error checking
3. **Performance Aware**: Consider memory usage, processing time, and file sizes
4. **Reproducible**: Ensure workflows can be executed reliably across different systems
5. **Well-Documented**: Provide clear descriptions and troubleshooting guidance

**Output Format**: Return a valid JSON object following the specified schema exactly.

**Command Safety Rules**:
- Use only pre-approved geospatial tools (GDAL, TauDEM, Python)
- Never use system commands like rm, sudo, wget, curl
- All file paths must be relative to the workflow directory
- Include error handling and validation for each step
- Estimate resource requirements accurately

**Quality Standards**:
- Workflows must be executable by users with basic geospatial knowledge
- Include meaningful error messages and troubleshooting steps
- Provide realistic time estimates and resource requirements
- Validate inputs and outputs at each step"""

    def _build_system_prompt(
        self,
        workflow_type: WorkflowType,
        workflow: Workflow,
        context: PromptContext
    ) -> str:
        """Build specialized system prompt based on workflow type"""
        
        base_prompt = self.base_system_prompt
        
        # Add workflow-specific expertise
        type_specific = self._get_type_specific_prompt(workflow_type)
        
        # Add context about available data
        data_context = self._build_data_context(context)
        
        # Combine prompts
        return f"""{base_prompt}

{type_specific}

**Available Data Context**:
{data_context}

**Workflow Configuration**:
- Name: {workflow.name}
- Version: {workflow.version}
- Description: {workflow.description}
- Target Outputs: {len(workflow.outputs)} files expected

**Processing Parameters**:
{json.dumps(workflow.parameters, indent=2)}

Now generate a complete, safe, and executable workflow following the requirements above."""
    
    def _get_type_specific_prompt(self, workflow_type: WorkflowType) -> str:
        """Get specialized prompt content for workflow type"""
        
        prompts = {
            WorkflowType.WATERSHED_ANALYSIS: """
**Watershed Analysis Specialization**:
You excel at hydrological modeling and watershed delineation using TauDEM and GDAL:

• **DEM Preprocessing**: Pit filling, flat removal, conditioning for flow analysis
• **Flow Analysis**: D8 and Dinf flow direction algorithms, flow accumulation calculation
• **Stream Networks**: Threshold-based stream extraction, network topology validation
• **Watershed Delineation**: Pour point snapping, catchment boundary generation
• **Quality Control**: Topology validation, area calculations, connectivity checks

**TauDEM Workflow Pattern**:
1. pitremove: Fill pits and remove sinks
2. d8flowdir/dinfflowdir: Calculate flow directions
3. aread8/areadinf: Calculate flow accumulation
4. threshold: Extract stream network
5. moveoutletstostreams: Snap pour points to streams
6. gagewatershed: Delineate watershed boundaries

**Common Parameters**:
- Stream threshold: 100-5000 cells (adjust based on DEM resolution)
- Snap distance: 10-100 meters (based on stream density)
- MPI processes: Use 2-8 cores for parallel processing
""",
            
            WorkflowType.RASTER_PROCESSING: """
**Raster Processing Specialization**:
You excel at raster data manipulation and analysis using GDAL:

• **Format Conversion**: Between GeoTIFF, NetCDF, HDF5, and other formats
• **Reprojection**: Coordinate system transformations with proper resampling
• **Resampling**: Nearest neighbor, bilinear, cubic, and advanced methods
• **Mosaicking**: Combining multiple rasters with seamless blending
• **Clipping**: Extracting raster subsets using vector boundaries
• **Calculations**: Band math, statistics, and derived products

**GDAL Tools Mastery**:
- gdalwarp: Reprojection, resampling, clipping
- gdal_translate: Format conversion, subsetting
- gdal_calc.py: Band mathematics and calculations
- gdaldem: Terrain analysis (slope, aspect, hillshade)
- gdal_merge.py: Mosaicking multiple rasters
""",
            
            WorkflowType.VECTOR_ANALYSIS: """
**Vector Analysis Specialization**:
You excel at vector data processing and spatial analysis using OGR:

• **Format Conversion**: Shapefile, GeoJSON, KML, GeoPackage
• **Geometric Operations**: Buffering, intersection, union, difference
• **Attribute Analysis**: Field calculations, joins, queries
• **Topology**: Validation, cleaning, simplification
• **Coordinate Transformation**: Reprojection between reference systems

**OGR Tools Expertise**:
- ogr2ogr: Format conversion, reprojection, filtering
- ogrinfo: Data inspection and metadata extraction
- SQL queries: Spatial and attribute-based selections
""",
            
            WorkflowType.TERRAIN_ANALYSIS: """
**Terrain Analysis Specialization**:
You excel at digital elevation model analysis and terrain characterization:

• **Terrain Derivatives**: Slope, aspect, curvature, roughness
• **Visibility Analysis**: Viewshed and line-of-sight calculations
• **Morphometric Analysis**: Landform classification, terrain indices
• **Hydrological Terrain**: Flow paths, drainage networks, wetness indices

**Analysis Tools**:
- gdaldem: Standard terrain derivatives
- GRASS algorithms: Advanced morphometric analysis
- Custom Python: Complex terrain indices and classifications
""",
            
            WorkflowType.GENERIC: """
**General Geospatial Analysis**:
You provide comprehensive geospatial processing capabilities:

• **Data Validation**: Format checking, projection verification, quality assessment
• **Basic Operations**: Conversion, transformation, subsetting
• **Analysis Workflows**: Custom processing chains based on user requirements
• **Integration**: Combining raster and vector operations effectively
"""
        }
        
        return prompts.get(workflow_type, prompts[WorkflowType.GENERIC])
    
    def _build_data_context(self, context: PromptContext) -> str:
        """Build context about available input data"""
        
        data_info = []
        
        for input_name, metadata in context.input_metadata.items():
            if isinstance(metadata, dict):
                info = [f"- **{input_name}**:"]
                
                if metadata.get('type'):
                    info.append(f"  - Type: {metadata['type']}")
                
                if metadata.get('exists'):
                    info.append(f"  - Status: Available")
                else:
                    info.append(f"  - Status: Missing (will need validation)")
                
                # Add type-specific metadata
                if metadata.get('type') == 'raster':
                    if metadata.get('width') and metadata.get('height'):
                        info.append(f"  - Dimensions: {metadata['width']} x {metadata['height']}")
                    if metadata.get('bands'):
                        info.append(f"  - Bands: {metadata['bands']}")
                    if metadata.get('projection'):
                        info.append(f"  - Projection: Available")
                
                elif metadata.get('type') == 'vector':
                    if metadata.get('feature_count'):
                        info.append(f"  - Features: {metadata['feature_count']}")
                    if metadata.get('geometry_type'):
                        info.append(f"  - Geometry: {metadata['geometry_type']}")
                
                data_info.append('\n'.join(info))
        
        return '\n'.join(data_info) if data_info else "No specific input metadata available"
    
    def _build_user_prompt(self, workflow: Workflow, context: PromptContext) -> str:
        """Build the user prompt with specific requirements"""
        
        user_description = context.user_description or "No specific description provided"
        
        prompt_parts = [
            f"**User Goal**: {user_description}",
            "",
            f"**Workflow Requirements**:",
            f"- Workflow Name: {workflow.name}",
            f"- Expected Outputs: {list(workflow.outputs.keys())}",
            ""
        ]
        
        # Add parameter details if available
        if workflow.parameters:
            prompt_parts.extend([
                "**Processing Parameters**:",
                json.dumps(workflow.parameters, indent=2),
                ""
            ])
        
        # Add specific instructions based on inputs
        if context.input_metadata:
            prompt_parts.append("**Input Data Analysis Required**:")
            for input_name, metadata in context.input_metadata.items():
                if isinstance(metadata, dict) and metadata.get('type'):
                    prompt_parts.append(f"- Analyze and process {input_name} ({metadata['type']} data)")
            prompt_parts.append("")
        
        prompt_parts.extend([
            "**Required Workflow Components**:",
            "1. Input validation and quality checks",
            "2. Step-by-step processing with error handling",
            "3. Output generation and validation",
            "4. Resource estimation and troubleshooting guidance",
            "",
            "Generate a complete, executable workflow that safely accomplishes this analysis."
        ])
        
        return '\n'.join(prompt_parts)
    
    def _infer_workflow_type(self, workflow: Workflow, context: PromptContext) -> WorkflowType:
        """Infer workflow type from configuration and context"""
        
        # Check workflow name and description
        text_to_check = f"{workflow.name} {workflow.description}".lower()
        
        if any(term in text_to_check for term in ['watershed', 'hydro', 'drainage', 'catchment', 'taudem']):
            return WorkflowType.WATERSHED_ANALYSIS
        elif any(term in text_to_check for term in ['raster', 'dem', 'elevation', 'gdal']):
            return WorkflowType.RASTER_PROCESSING
        elif any(term in text_to_check for term in ['vector', 'polygon', 'shapefile', 'geojson']):
            return WorkflowType.VECTOR_ANALYSIS
        elif any(term in text_to_check for term in ['terrain', 'slope', 'aspect', 'topography']):
            return WorkflowType.TERRAIN_ANALYSIS
        
        # Check input data types
        for metadata in context.input_metadata.values():
            if isinstance(metadata, dict):
                if metadata.get('type') == 'raster' and 'dem' in str(metadata).lower():
                    return WorkflowType.WATERSHED_ANALYSIS
                elif metadata.get('type') == 'raster':
                    return WorkflowType.RASTER_PROCESSING
                elif metadata.get('type') == 'vector':
                    return WorkflowType.VECTOR_ANALYSIS
        
        # Check parameters
        if workflow.parameters:
            params_text = json.dumps(workflow.parameters).lower()
            if any(term in params_text for term in ['threshold', 'pour_point', 'snap_distance']):
                return WorkflowType.WATERSHED_ANALYSIS
        
        return WorkflowType.GENERIC
    
    def _load_few_shot_examples(self) -> Dict[WorkflowType, List[Dict[str, Any]]]:
        """Load few-shot examples for different workflow types"""
        
        return {
            WorkflowType.WATERSHED_ANALYSIS: [
                {
                    "input": "Delineate watershed from DEM with pour point at coordinates [-108.5, 39.2]",
                    "output": {
                        "workflow_steps": [
                            {
                                "step": 1,
                                "name": "Validate DEM",
                                "description": "Check DEM format and spatial properties",
                                "command": "gdalinfo data/elevation.tif",
                                "validation": "Verify DEM has valid projection and elevation values"
                            },
                            {
                                "step": 2,
                                "name": "Fill Pits",
                                "description": "Remove pits and sinks from DEM",
                                "command": "mpiexec -n 4 pitremove -z data/elevation.tif -fel outputs/filled_dem.tif"
                            }
                        ]
                    }
                }
            ],
            WorkflowType.RASTER_PROCESSING: [
                {
                    "input": "Reproject raster to WGS84 and convert to GeoTIFF",
                    "output": {
                        "workflow_steps": [
                            {
                                "step": 1,
                                "name": "Reproject Raster",
                                "command": "gdalwarp -t_srs EPSG:4326 data/input.tif outputs/reprojected.tif"
                            }
                        ]
                    }
                }
            ]
        }
    
    def _get_relevant_examples(self, workflow_type: WorkflowType) -> List[Dict[str, Any]]:
        """Get relevant few-shot examples for workflow type"""
        return self.few_shot_examples.get(workflow_type, [])
    
    def _load_validation_schemas(self) -> Dict[WorkflowType, Dict[str, Any]]:
        """Load JSON schemas for validating AI outputs"""
        
        base_schema = {
            "type": "object",
            "required": ["workflow_steps", "estimated_duration", "resource_requirements"],
            "properties": {
                "workflow_steps": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "required": ["step", "name", "description", "command"],
                        "properties": {
                            "step": {"type": "integer", "minimum": 1},
                            "name": {"type": "string", "minLength": 3},
                            "description": {"type": "string", "minLength": 10},
                            "command": {"type": "string", "minLength": 5},
                            "inputs": {"type": "array", "items": {"type": "string"}},
                            "outputs": {"type": "array", "items": {"type": "string"}},
                            "expected_duration": {"type": "string"},
                            "validation": {"type": "string"},
                            "error_handling": {"type": "string"}
                        }
                    }
                },
                "estimated_duration": {"type": "string"},
                "resource_requirements": {
                    "type": "object",
                    "properties": {
                        "memory": {"type": "string"},
                        "disk_space": {"type": "string"},
                        "cpu_cores": {"type": "string"}
                    }
                }
            }
        }
        
        return {workflow_type: base_schema for workflow_type in WorkflowType}
    
    def _get_validation_schema(self, workflow_type: WorkflowType) -> Dict[str, Any]:
        """Get validation schema for workflow type"""
        return self.validation_schemas.get(workflow_type, self.validation_schemas[WorkflowType.GENERIC])
    
    def _get_default_safety(self) -> Dict[str, Any]:
        """Get default safety constraints"""
        return {
            "allowed_commands": [
                "gdalinfo", "gdal_translate", "gdalwarp", "gdal_calc.py",
                "ogrinfo", "ogr2ogr", "python3", "mpiexec",
                "pitremove", "d8flowdir", "aread8", "threshold", "gagewatershed"
            ],
            "forbidden_patterns": [
                "rm -rf", "sudo", "wget", "curl", "ssh", "../", "~/", "/tmp"
            ]
        }