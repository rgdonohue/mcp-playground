"""Tests for workflow engine functionality"""

import pytest
import tempfile
import yaml
from pathlib import Path
from unittest.mock import patch, MagicMock

from mcp_playground.core.workflow import (
    WorkflowEngine, WorkflowConfig, PromptConfig, Workflow
)
from mcp_playground.core.validation import ValidationLevel


class TestWorkflowConfig:
    """Test WorkflowConfig validation"""
    
    def test_valid_config(self):
        """Test valid configuration creation"""
        config_data = {
            "workflow": "test-workflow",
            "version": "1.0",
            "description": "Test workflow",
            "inputs": {"data": "./data/test.tif"},
            "parameters": {"threshold": 100},
            "outputs": {"result": "./outputs/result.tif"},
            "ai": {"model": "gpt-4", "temperature": 0.1}
        }
        
        config = WorkflowConfig(**config_data)
        
        assert config.workflow == "test-workflow"
        assert config.version == "1.0"
        assert config.description == "Test workflow"
        assert config.inputs["data"] == "./data/test.tif"
        assert config.parameters["threshold"] == 100
        assert config.ai["model"] == "gpt-4"
    
    def test_minimal_config(self):
        """Test minimal valid configuration"""
        config_data = {
            "workflow": "minimal",
            "version": "1.0"
        }
        
        config = WorkflowConfig(**config_data)
        
        assert config.workflow == "minimal"
        assert config.version == "1.0"
        assert config.inputs == {}
        assert config.parameters == {}
        assert config.ai["model"] == "gpt-4"  # default
    
    def test_invalid_config(self):
        """Test invalid configuration raises error"""
        with pytest.raises(Exception):  # Pydantic ValidationError
            WorkflowConfig()  # Missing required fields


class TestPromptConfig:
    """Test PromptConfig validation"""
    
    def test_valid_prompt(self):
        """Test valid prompt configuration"""
        prompt_data = {
            "system_prompt": "You are a geospatial analysis expert.",
            "context_injection": [
                {"workflow_config": "{{ config }}"},
                {"input_data": "{{ input_files }}"}
            ],
            "safety": {
                "allowed_commands": ["gdalinfo", "gdal_translate"],
                "forbidden_patterns": ["rm -rf", "sudo"]
            },
            "output_format": "JSON format with steps array"
        }
        
        prompt = PromptConfig(**prompt_data)
        
        assert "geospatial analysis expert" in prompt.system_prompt
        assert len(prompt.context_injection) == 2
        assert "gdalinfo" in prompt.safety["allowed_commands"]
        assert prompt.output_format == "JSON format with steps array"
    
    def test_minimal_prompt(self):
        """Test minimal valid prompt"""
        prompt_data = {
            "system_prompt": "Basic AI instructions"
        }
        
        prompt = PromptConfig(**prompt_data)
        
        assert prompt.system_prompt == "Basic AI instructions"
        assert prompt.context_injection == []
        assert prompt.safety == {}


class TestWorkflowEngine:
    """Test WorkflowEngine functionality"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.workflow_path = Path(self.temp_dir)
        
        # Create test configuration files
        self.config_data = {
            "workflow": "test-workflow",
            "version": "1.0",
            "description": "Test workflow for unit tests",
            "inputs": {
                "dem_path": "./data/elevation.tif",
                "pour_point": [-108.5, 39.2]
            },
            "parameters": {
                "threshold": 1000,
                "snap_distance": 30
            },
            "outputs": {
                "watershed": "./outputs/watershed.geojson",
                "streams": "./outputs/streams.geojson"
            },
            "ai": {
                "model": "gpt-4",
                "temperature": 0.1
            }
        }
        
        self.prompt_data = {
            "system_prompt": "You are a watershed analysis expert.",
            "context_injection": [
                {"workflow_config": "{{ config }}"},
                {"dem_info": "{{ input_metadata.dem_path }}"}
            ],
            "safety": {
                "allowed_commands": ["gdalinfo", "pitremove", "gagewatershed"],
                "forbidden_patterns": ["rm -rf", "sudo"]
            },
            "output_format": "Generate JSON workflow steps"
        }
        
        # Write config files
        with open(self.workflow_path / "config.yaml", 'w') as f:
            yaml.dump(self.config_data, f)
        
        with open(self.workflow_path / "prompt.yaml", 'w') as f:
            yaml.dump(self.prompt_data, f)
        
        # Create directories
        (self.workflow_path / "data").mkdir()
        (self.workflow_path / "outputs").mkdir()
        (self.workflow_path / "logs").mkdir()
    
    def test_load_workflow_success(self):
        """Test successful workflow loading"""
        engine = WorkflowEngine(self.workflow_path)
        workflow = engine.load_workflow()
        
        assert workflow.name == "test-workflow"
        assert workflow.version == "1.0"
        assert workflow.description == "Test workflow for unit tests"
        assert workflow.inputs["dem_path"] == "./data/elevation.tif"
        assert workflow.parameters["threshold"] == 1000
        assert "watershed analysis expert" in workflow.prompt.system_prompt
    
    def test_load_workflow_missing_config(self):
        """Test workflow loading with missing config file"""
        # Remove config file
        (self.workflow_path / "config.yaml").unlink()
        
        engine = WorkflowEngine(self.workflow_path)
        
        with pytest.raises(FileNotFoundError):
            engine.load_workflow()
    
    def test_load_workflow_missing_prompt(self):
        """Test workflow loading with missing prompt file"""
        # Remove prompt file
        (self.workflow_path / "prompt.yaml").unlink()
        
        engine = WorkflowEngine(self.workflow_path)
        
        with pytest.raises(FileNotFoundError):
            engine.load_workflow()
    
    def test_load_workflow_invalid_yaml(self):
        """Test workflow loading with invalid YAML"""
        # Write invalid YAML
        with open(self.workflow_path / "config.yaml", 'w') as f:
            f.write("invalid: yaml: content: [")
        
        engine = WorkflowEngine(self.workflow_path)
        
        with pytest.raises(yaml.YAMLError):
            engine.load_workflow()
    
    def test_validate_workflow(self):
        """Test workflow validation"""
        engine = WorkflowEngine(self.workflow_path)
        workflow = engine.load_workflow()
        
        result = engine.validate_workflow(workflow)
        
        # Should have some warnings but be generally valid
        assert isinstance(result.score, float)
        assert 0 <= result.score <= 100
        assert isinstance(result.issues, list)
    
    def test_get_workflow_metadata(self):
        """Test workflow metadata extraction"""
        engine = WorkflowEngine(self.workflow_path)
        workflow = engine.load_workflow()
        
        metadata = engine.get_workflow_metadata(workflow)
        
        assert metadata["workflow"]["name"] == "test-workflow"
        assert metadata["workflow"]["version"] == "1.0"
        assert "dem_path" in metadata["inputs"]
        assert metadata["parameters"]["threshold"] == 1000
    
    def test_custom_config_file(self):
        """Test loading with custom config file"""
        # Create alternative config
        alt_config = self.config_data.copy()
        alt_config["workflow"] = "alternative-workflow"
        
        with open(self.workflow_path / "alt_config.yaml", 'w') as f:
            yaml.dump(alt_config, f)
        
        engine = WorkflowEngine(self.workflow_path)
        workflow = engine.load_workflow(config_file="alt_config.yaml")
        
        assert workflow.name == "alternative-workflow"


class TestWorkflow:
    """Test Workflow class functionality"""
    
    def test_workflow_properties(self):
        """Test workflow property access"""
        config = WorkflowConfig(
            workflow="test",
            version="1.0",
            inputs={"data": "./data/test.tif"},
            parameters={"param1": "value1"},
            outputs={"result": "./outputs/result.tif"}
        )
        
        prompt = PromptConfig(
            system_prompt="Test prompt"
        )
        
        workflow = Workflow(
            name="test",
            version="1.0",
            description="Test workflow",
            config=config,
            prompt=prompt
        )
        
        assert workflow.inputs == {"data": "./data/test.tif"}
        assert workflow.parameters == {"param1": "value1"}
        assert workflow.outputs == {"result": "./outputs/result.tif"}


@pytest.fixture
def sample_workflow_dir():
    """Create a sample workflow directory for testing"""
    with tempfile.TemporaryDirectory() as temp_dir:
        workflow_path = Path(temp_dir)
        
        # Create sample files
        config = {
            "workflow": "sample",
            "version": "1.0",
            "inputs": {"data": "./data/sample.tif"},
            "parameters": {"threshold": 100},
            "outputs": {"result": "./outputs/result.tif"}
        }
        
        prompt = {
            "system_prompt": "Sample AI prompt",
            "safety": {"allowed_commands": ["gdalinfo"]}
        }
        
        with open(workflow_path / "config.yaml", 'w') as f:
            yaml.dump(config, f)
        
        with open(workflow_path / "prompt.yaml", 'w') as f:
            yaml.dump(prompt, f)
        
        # Create directories
        (workflow_path / "data").mkdir()
        (workflow_path / "outputs").mkdir()
        (workflow_path / "logs").mkdir()
        
        yield workflow_path


def test_workflow_integration(sample_workflow_dir):
    """Integration test for complete workflow loading and validation"""
    engine = WorkflowEngine(sample_workflow_dir)
    
    # Load workflow
    workflow = engine.load_workflow()
    assert workflow.name == "sample"
    
    # Validate workflow
    result = engine.validate_workflow(workflow)
    assert isinstance(result.score, float)
    
    # Get metadata
    metadata = engine.get_workflow_metadata(workflow)
    assert metadata["workflow"]["name"] == "sample"