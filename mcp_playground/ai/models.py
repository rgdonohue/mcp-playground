"""AI model integration and management"""

import json
import time
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import asyncio

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False


class ModelType(Enum):
    """Available AI model types"""
    GPT_4 = "gpt-4"
    GPT_4_TURBO = "gpt-4-turbo-preview"
    GPT_35_TURBO = "gpt-3.5-turbo"
    CLAUDE_3_OPUS = "claude-3-opus-20240229"
    CLAUDE_3_SONNET = "claude-3-sonnet-20240229"
    CLAUDE_3_HAIKU = "claude-3-haiku-20240307"


@dataclass
class ModelResponse:
    """Response from an AI model"""
    success: bool
    content: str
    model_used: str
    tokens_used: Optional[int] = None
    cost_estimate: Optional[float] = None
    generation_time: Optional[float] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class ModelConfig:
    """Configuration for an AI model"""
    model_type: ModelType
    api_key: Optional[str] = None
    max_tokens: int = 3000
    temperature: float = 0.1
    timeout: int = 60
    retry_attempts: int = 3
    retry_delay: float = 1.0


class AIModelManager:
    """Manages AI model interactions with fallback support"""
    
    def __init__(self, configs: List[ModelConfig]):
        self.configs = configs
        self.logger = logging.getLogger(__name__)
        
        # Initialize clients
        self.openai_client = None
        self.anthropic_client = None
        
        self._setup_clients()
        
        # Token cost mapping (approximate USD per 1K tokens)
        self.token_costs = {
            ModelType.GPT_4: {"input": 0.03, "output": 0.06},
            ModelType.GPT_4_TURBO: {"input": 0.01, "output": 0.03},
            ModelType.GPT_35_TURBO: {"input": 0.0015, "output": 0.002},
            ModelType.CLAUDE_3_OPUS: {"input": 0.015, "output": 0.075},
            ModelType.CLAUDE_3_SONNET: {"input": 0.003, "output": 0.015},
            ModelType.CLAUDE_3_HAIKU: {"input": 0.00025, "output": 0.00125},
        }
    
    def _setup_clients(self):
        """Initialize AI client connections"""
        if OPENAI_AVAILABLE:
            # Find OpenAI config
            openai_config = next(
                (c for c in self.configs if c.model_type.value.startswith('gpt')), 
                None
            )
            if openai_config and openai_config.api_key:
                self.openai_client = openai.OpenAI(api_key=openai_config.api_key)
                self.logger.info("OpenAI client initialized")
        
        if ANTHROPIC_AVAILABLE:
            # Find Anthropic config
            anthropic_config = next(
                (c for c in self.configs if c.model_type.value.startswith('claude')), 
                None
            )
            if anthropic_config and anthropic_config.api_key:
                self.anthropic_client = anthropic.Anthropic(api_key=anthropic_config.api_key)
                self.logger.info("Anthropic client initialized")
    
    async def generate_workflow(
        self,
        system_prompt: str,
        user_prompt: str,
        preferred_model: Optional[ModelType] = None
    ) -> ModelResponse:
        """Generate workflow using AI models with fallback"""
        
        # Order models by preference
        ordered_configs = self._order_configs_by_preference(preferred_model)
        
        last_error = None
        
        for config in ordered_configs:
            try:
                self.logger.info(f"Attempting generation with {config.model_type.value}")
                
                start_time = time.time()
                
                if config.model_type.value.startswith('gpt'):
                    response = await self._call_openai(config, system_prompt, user_prompt)
                elif config.model_type.value.startswith('claude'):
                    response = await self._call_anthropic(config, system_prompt, user_prompt)
                else:
                    continue
                
                generation_time = time.time() - start_time
                response.generation_time = generation_time
                
                if response.success:
                    self.logger.info(
                        f"Successfully generated workflow with {config.model_type.value} "
                        f"in {generation_time:.2f}s"
                    )
                    return response
                else:
                    last_error = response.error
                    self.logger.warning(f"Model {config.model_type.value} failed: {response.error}")
                    
            except Exception as e:
                last_error = str(e)
                self.logger.error(f"Error with {config.model_type.value}: {e}")
                continue
        
        # All models failed
        return ModelResponse(
            success=False,
            content="",
            model_used="none",
            error=f"All models failed. Last error: {last_error}"
        )
    
    async def _call_openai(
        self,
        config: ModelConfig,
        system_prompt: str,
        user_prompt: str
    ) -> ModelResponse:
        """Call OpenAI API"""
        
        if not self.openai_client:
            return ModelResponse(
                success=False,
                content="",
                model_used=config.model_type.value,
                error="OpenAI client not initialized"
            )
        
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = await asyncio.to_thread(
                self.openai_client.chat.completions.create,
                model=config.model_type.value,
                messages=messages,
                max_tokens=config.max_tokens,
                temperature=config.temperature,
                timeout=config.timeout
            )
            
            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens
            
            # Calculate cost
            cost_estimate = self._calculate_openai_cost(
                config.model_type,
                response.usage.prompt_tokens,
                response.usage.completion_tokens
            )
            
            return ModelResponse(
                success=True,
                content=content,
                model_used=config.model_type.value,
                tokens_used=tokens_used,
                cost_estimate=cost_estimate,
                metadata={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens
                }
            )
            
        except Exception as e:
            return ModelResponse(
                success=False,
                content="",
                model_used=config.model_type.value,
                error=str(e)
            )
    
    async def _call_anthropic(
        self,
        config: ModelConfig,
        system_prompt: str,
        user_prompt: str
    ) -> ModelResponse:
        """Call Anthropic API"""
        
        if not self.anthropic_client:
            return ModelResponse(
                success=False,
                content="",
                model_used=config.model_type.value,
                error="Anthropic client not initialized"
            )
        
        try:
            response = await asyncio.to_thread(
                self.anthropic_client.messages.create,
                model=config.model_type.value,
                max_tokens=config.max_tokens,
                temperature=config.temperature,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
                timeout=config.timeout
            )
            
            content = response.content[0].text
            tokens_used = response.usage.input_tokens + response.usage.output_tokens
            
            # Calculate cost
            cost_estimate = self._calculate_anthropic_cost(
                config.model_type,
                response.usage.input_tokens,
                response.usage.output_tokens
            )
            
            return ModelResponse(
                success=True,
                content=content,
                model_used=config.model_type.value,
                tokens_used=tokens_used,
                cost_estimate=cost_estimate,
                metadata={
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens
                }
            )
            
        except Exception as e:
            return ModelResponse(
                success=False,
                content="",
                model_used=config.model_type.value,
                error=str(e)
            )
    
    def _order_configs_by_preference(self, preferred: Optional[ModelType]) -> List[ModelConfig]:
        """Order configurations by preference and availability"""
        
        # Filter available configs
        available_configs = []
        
        for config in self.configs:
            if config.model_type.value.startswith('gpt') and self.openai_client:
                available_configs.append(config)
            elif config.model_type.value.startswith('claude') and self.anthropic_client:
                available_configs.append(config)
        
        if not available_configs:
            return []
        
        # Sort by preference
        if preferred:
            # Put preferred model first
            preferred_configs = [c for c in available_configs if c.model_type == preferred]
            other_configs = [c for c in available_configs if c.model_type != preferred]
            return preferred_configs + other_configs
        else:
            # Default ordering: GPT-4 > Claude 3 Sonnet > GPT-3.5 > others
            priority_order = [
                ModelType.GPT_4,
                ModelType.GPT_4_TURBO,
                ModelType.CLAUDE_3_SONNET,
                ModelType.GPT_35_TURBO,
                ModelType.CLAUDE_3_OPUS,
                ModelType.CLAUDE_3_HAIKU
            ]
            
            ordered = []
            for model_type in priority_order:
                matching = [c for c in available_configs if c.model_type == model_type]
                ordered.extend(matching)
            
            # Add any remaining configs
            remaining = [c for c in available_configs if c not in ordered]
            ordered.extend(remaining)
            
            return ordered
    
    def _calculate_openai_cost(
        self,
        model_type: ModelType,
        prompt_tokens: int,
        completion_tokens: int
    ) -> float:
        """Calculate estimated cost for OpenAI API call"""
        
        if model_type not in self.token_costs:
            return 0.0
        
        costs = self.token_costs[model_type]
        
        input_cost = (prompt_tokens / 1000) * costs["input"]
        output_cost = (completion_tokens / 1000) * costs["output"]
        
        return input_cost + output_cost
    
    def _calculate_anthropic_cost(
        self,
        model_type: ModelType,
        input_tokens: int,
        output_tokens: int
    ) -> float:
        """Calculate estimated cost for Anthropic API call"""
        
        if model_type not in self.token_costs:
            return 0.0
        
        costs = self.token_costs[model_type]
        
        input_cost = (input_tokens / 1000) * costs["input"]
        output_cost = (output_tokens / 1000) * costs["output"]
        
        return input_cost + output_cost
    
    def get_available_models(self) -> List[ModelType]:
        """Get list of available models"""
        available = []
        
        for config in self.configs:
            if config.model_type.value.startswith('gpt') and self.openai_client:
                available.append(config.model_type)
            elif config.model_type.value.startswith('claude') and self.anthropic_client:
                available.append(config.model_type)
        
        return available
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about configured models"""
        return {
            "available_models": [m.value for m in self.get_available_models()],
            "openai_available": self.openai_client is not None,
            "anthropic_available": self.anthropic_client is not None,
            "total_configs": len(self.configs)
        }


class MockAIModelManager(AIModelManager):
    """Mock AI model manager for testing and development"""
    
    def __init__(self):
        # Initialize with mock configs
        super().__init__([])
        self.logger = logging.getLogger(__name__)
    
    async def generate_workflow(
        self,
        system_prompt: str,
        user_prompt: str,
        preferred_model: Optional[ModelType] = None
    ) -> ModelResponse:
        """Generate mock workflow response"""
        
        # Simulate processing time
        await asyncio.sleep(2.0)
        
        # Generate mock workflow based on prompt content
        mock_workflow = self._generate_mock_workflow(user_prompt)
        
        return ModelResponse(
            success=True,
            content=json.dumps(mock_workflow, indent=2),
            model_used="mock-gpt-4",
            tokens_used=1500,
            cost_estimate=0.045,
            generation_time=2.0,
            metadata={"mock": True}
        )
    
    def _generate_mock_workflow(self, user_prompt: str) -> Dict[str, Any]:
        """Generate a realistic mock workflow"""
        
        # Determine workflow type from prompt
        if "watershed" in user_prompt.lower() or "dem" in user_prompt.lower():
            return {
                "workflow_steps": [
                    {
                        "step": 1,
                        "name": "Validate DEM Input",
                        "description": "Check DEM file format and spatial properties",
                        "command": "gdalinfo data/elevation.tif",
                        "inputs": ["data/elevation.tif"],
                        "outputs": ["logs/dem_info.txt"],
                        "expected_duration": "10 seconds",
                        "validation": "Verify DEM has valid projection and data",
                        "error_handling": "Check if file exists and is readable"
                    },
                    {
                        "step": 2,
                        "name": "Fill DEM Pits",
                        "description": "Remove pits and sinks from elevation data",
                        "command": "mpiexec -n 4 pitremove -z data/elevation.tif -fel outputs/filled_dem.tif",
                        "inputs": ["data/elevation.tif"],
                        "outputs": ["outputs/filled_dem.tif"],
                        "expected_duration": "2-5 minutes",
                        "validation": "Check output file size and no-data values",
                        "error_handling": "Verify TauDEM installation and MPI availability"
                    },
                    {
                        "step": 3,
                        "name": "Calculate Flow Direction",
                        "description": "Compute D8 flow direction from filled DEM",
                        "command": "mpiexec -n 4 d8flowdir -fel outputs/filled_dem.tif -p outputs/flow_direction.tif -sd8 outputs/slope.tif",
                        "inputs": ["outputs/filled_dem.tif"],
                        "outputs": ["outputs/flow_direction.tif", "outputs/slope.tif"],
                        "expected_duration": "3-8 minutes",
                        "validation": "Verify flow direction values are in valid range",
                        "error_handling": "Check memory usage and disk space"
                    },
                    {
                        "step": 4,
                        "name": "Calculate Flow Accumulation",
                        "description": "Compute flow accumulation from flow direction",
                        "command": "mpiexec -n 4 aread8 -p outputs/flow_direction.tif -ad8 outputs/flow_accumulation.tif",
                        "inputs": ["outputs/flow_direction.tif"],
                        "outputs": ["outputs/flow_accumulation.tif"],
                        "expected_duration": "2-6 minutes",
                        "validation": "Check accumulation values are reasonable",
                        "error_handling": "Monitor memory usage for large DEMs"
                    },
                    {
                        "step": 5,
                        "name": "Generate Stream Network",
                        "description": "Create stream network using threshold",
                        "command": "mpiexec -n 4 threshold -ssa outputs/flow_accumulation.tif -src outputs/stream_raster.tif -thresh 1000",
                        "inputs": ["outputs/flow_accumulation.tif"],
                        "outputs": ["outputs/stream_raster.tif"],
                        "expected_duration": "1-3 minutes",
                        "validation": "Verify stream network connectivity",
                        "error_handling": "Adjust threshold if no streams found"
                    },
                    {
                        "step": 6,
                        "name": "Delineate Watershed",
                        "description": "Delineate watershed from pour point",
                        "command": "mpiexec -n 4 gagewatershed -p outputs/flow_direction.tif -gw outputs/watershed.tif -o data/pour_point.shp -id 1",
                        "inputs": ["outputs/flow_direction.tif", "data/pour_point.shp"],
                        "outputs": ["outputs/watershed.tif"],
                        "expected_duration": "1-2 minutes",
                        "validation": "Check watershed covers expected area",
                        "error_handling": "Verify pour point is within DEM extent"
                    },
                    {
                        "step": 7,
                        "name": "Convert to Vector",
                        "description": "Convert raster outputs to vector format",
                        "command": "gdal_polygonize.py outputs/watershed.tif -f GeoJSON outputs/watershed.geojson",
                        "inputs": ["outputs/watershed.tif"],
                        "outputs": ["outputs/watershed.geojson"],
                        "expected_duration": "30 seconds",
                        "validation": "Verify polygon topology is valid",
                        "error_handling": "Check GDAL installation and file permissions"
                    }
                ],
                "prerequisites": [
                    "TauDEM installed with MPI support",
                    "GDAL/OGR tools available",
                    "Sufficient disk space (5x input DEM size)",
                    "At least 4GB RAM for moderate-sized DEMs"
                ],
                "validation_checks": [
                    "Verify all output files were created",
                    "Check watershed area is reasonable",
                    "Validate stream network connectivity",
                    "Confirm pour point is within watershed"
                ],
                "output_summary": {
                    "primary_outputs": [
                        "outputs/watershed.geojson",
                        "outputs/stream_raster.tif",
                        "outputs/flow_accumulation.tif"
                    ],
                    "intermediate_files": [
                        "outputs/filled_dem.tif",
                        "outputs/flow_direction.tif",
                        "outputs/slope.tif"
                    ],
                    "log_files": [
                        "logs/dem_info.txt",
                        "logs/execution.log"
                    ]
                },
                "estimated_duration": "10-25 minutes",
                "resource_requirements": {
                    "memory": "4-8 GB RAM",
                    "disk_space": "5x input DEM size",
                    "cpu_cores": "4 cores recommended"
                },
                "troubleshooting": {
                    "common_issues": [
                        "MPI not found - install OpenMPI or MPICH",
                        "Out of memory - reduce DEM size or increase RAM",
                        "No streams found - lower threshold value",
                        "Pour point outside DEM - check coordinates"
                    ],
                    "solutions": [
                        "Use mpiexec -n 1 for single-core processing",
                        "Clip DEM to smaller study area",
                        "Try threshold values between 100-5000",
                        "Verify pour point projection matches DEM"
                    ]
                }
            }
        else:
            # Generic geospatial workflow
            return {
                "workflow_steps": [
                    {
                        "step": 1,
                        "name": "Data Validation",
                        "description": "Validate input geospatial data",
                        "command": "gdalinfo data/input.tif",
                        "inputs": ["data/input.tif"],
                        "outputs": ["logs/validation.txt"],
                        "expected_duration": "5 seconds",
                        "validation": "Check file format and projection",
                        "error_handling": "Verify file exists and is readable"
                    },
                    {
                        "step": 2,
                        "name": "Process Data",
                        "description": "Apply geospatial processing operations",
                        "command": "gdalwarp -t_srs EPSG:4326 data/input.tif outputs/processed.tif",
                        "inputs": ["data/input.tif"],
                        "outputs": ["outputs/processed.tif"],
                        "expected_duration": "1-5 minutes",
                        "validation": "Verify output projection and extent",
                        "error_handling": "Check GDAL installation and permissions"
                    }
                ],
                "prerequisites": ["GDAL tools installed"],
                "validation_checks": ["Verify output files created"],
                "output_summary": {
                    "primary_outputs": ["outputs/processed.tif"],
                    "intermediate_files": [],
                    "log_files": ["logs/validation.txt"]
                },
                "estimated_duration": "2-10 minutes",
                "resource_requirements": {
                    "memory": "1-4 GB RAM",
                    "disk_space": "2x input file size",
                    "cpu_cores": "1-2 cores"
                },
                "troubleshooting": {
                    "common_issues": ["GDAL not found", "Projection errors"],
                    "solutions": ["Install GDAL", "Check input projection"]
                }
            }
    
    def get_available_models(self) -> List[ModelType]:
        """Return mock available models"""
        return [ModelType.GPT_4, ModelType.CLAUDE_3_SONNET]