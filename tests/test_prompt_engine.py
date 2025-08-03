"""Tests for prompt template engine"""

import pytest
import tempfile
import json
from pathlib import Path
from datetime import datetime

from mcp_playground.core.prompt_engine import (
    PromptEngine, PromptContext, GeneratedPrompt, PromptDebugger
)
from mcp_playground.core.workflow import PromptConfig


class TestPromptContext:
    """Test PromptContext data class"""
    
    def test_create_context(self):
        """Test creating a prompt context"""
        context = PromptContext(
            workflow_config={"workflow": "test", "version": "1.0"},
            input_metadata={"dem_path": {"type": "raster", "exists": True}},
            user_description="Test workflow description",
            timestamp="2024-01-01T12:00:00",
            execution_id="test-123"
        )
        
        assert context.workflow_config["workflow"] == "test"
        assert context.input_metadata["dem_path"]["type"] == "raster"
        assert context.user_description == "Test workflow description"
        assert context.timestamp == "2024-01-01T12:00:00"
        assert context.execution_id == "test-123"


class TestGeneratedPrompt:
    """Test GeneratedPrompt data class"""
    
    def test_create_generated_prompt(self):
        """Test creating a generated prompt"""
        prompt = GeneratedPrompt(
            system_prompt="Generated system prompt",
            context_variables={"var1": "value1", "var2": "value2"},
            safety_constraints={"allowed_commands": ["gdalinfo"]},
            output_format="JSON format",
            metadata={"generation_time": "2024-01-01T12:00:00"}
        )
        
        assert prompt.system_prompt == "Generated system prompt"
        assert prompt.context_variables["var1"] == "value1"
        assert "gdalinfo" in prompt.safety_constraints["allowed_commands"]
        assert prompt.output_format == "JSON format"
        assert "generation_time" in prompt.metadata


class TestPromptEngine:
    """Test PromptEngine functionality"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.workflow_path = Path(self.temp_dir)
        self.engine = PromptEngine(self.workflow_path)
    
    def test_simple_template_rendering(self):
        """Test simple template rendering"""
        prompt_config = PromptConfig(
            system_prompt="Hello {{ user_description }}!",
            context_injection=[
                {"config_info": "Workflow: {{ config.workflow }}"}
            ]
        )
        
        context = PromptContext(
            workflow_config={"workflow": "test-workflow"},
            input_metadata={},
            user_description="world"
        )
        
        result = self.engine.generate_prompt(prompt_config, context)
        
        assert result.system_prompt == "Hello world!"
        assert result.context_variables["config_info"] == "Workflow: test-workflow"
    
    def test_complex_template_rendering(self):
        """Test complex template with filters and conditionals"""
        prompt_config = PromptConfig(
            system_prompt="""
You are analyzing: {{ config.workflow }}
Input data: {{ input_metadata | to_json }}
User goal: {{ user_description | default('No description') }}
""".strip(),
            context_injection=[
                {"dem_info": "{{ input_metadata.dem_path | format_metadata }}"},
                {"params": "{{ config.parameters | to_json }}"}
            ]
        )
        
        context = PromptContext(
            workflow_config={
                "workflow": "watershed-analysis",
                "parameters": {"threshold": 1000, "snap_distance": 30}
            },
            input_metadata={
                "dem_path": {"type": "raster", "width": 1000, "height": 1000}
            },
            user_description="Delineate watershed boundaries"
        )
        
        result = self.engine.generate_prompt(prompt_config, context)
        
        assert "watershed-analysis" in result.system_prompt
        assert "Delineate watershed boundaries" in result.system_prompt
        assert "threshold" in result.context_variables["params"]
        assert "1000" in result.context_variables["params"]
    
    def test_template_with_missing_variables(self):
        """Test template handling with missing variables"""
        prompt_config = PromptConfig(
            system_prompt="Processing {{ missing_variable | default('default_value') }}"
        )
        
        context = PromptContext(
            workflow_config={},
            input_metadata={}
        )
        
        result = self.engine.generate_prompt(prompt_config, context)
        
        assert "default_value" in result.system_prompt
    
    def test_safety_constraints_passthrough(self):
        """Test that safety constraints are passed through correctly"""
        safety_config = {
            "allowed_commands": ["gdalinfo", "gdal_translate"],
            "forbidden_patterns": ["rm -rf", "sudo"]
        }
        
        prompt_config = PromptConfig(
            system_prompt="Test prompt",
            safety=safety_config
        )
        
        context = PromptContext(
            workflow_config={},
            input_metadata={}
        )
        
        result = self.engine.generate_prompt(prompt_config, context)
        
        assert result.safety_constraints == safety_config
    
    def test_output_format_rendering(self):
        """Test output format template rendering"""
        prompt_config = PromptConfig(
            system_prompt="Test prompt",
            output_format="Generate {{ config.workflow }} workflow with {{ config.parameters | length }} parameters"
        )
        
        context = PromptContext(
            workflow_config={
                "workflow": "test-workflow",
                "parameters": {"param1": "value1", "param2": "value2"}
            },
            input_metadata={}
        )
        
        result = self.engine.generate_prompt(prompt_config, context)
        
        assert "test-workflow" in result.output_format
        assert "2 parameters" in result.output_format
    
    def test_metadata_generation(self):
        """Test that metadata is generated correctly"""
        prompt_config = PromptConfig(
            system_prompt="Test prompt with {{ config.workflow }}"
        )
        
        context = PromptContext(
            workflow_config={"workflow": "test"},
            input_metadata={}
        )
        
        result = self.engine.generate_prompt(prompt_config, context)
        
        assert "generation_time" in result.metadata
        assert "template_variables" in result.metadata
        assert "workflow_path" in result.metadata
        assert str(self.workflow_path) in result.metadata["workflow_path"]
    
    def test_custom_filters(self):
        """Test custom Jinja2 filters"""
        prompt_config = PromptConfig(
            system_prompt="Data: {{ data | to_json }}, Safe: {{ text | safe_string }}"
        )
        
        context = PromptContext(
            workflow_config={},
            input_metadata={},
        )
        
        # Add custom data to template context
        result = self.engine.generate_prompt(prompt_config, context)
        
        # Should not fail even with missing variables due to safe_string filter
        assert "Safe:" in result.system_prompt
    
    def test_validate_template(self):
        """Test template validation"""
        # Valid template
        valid_config = PromptConfig(
            system_prompt="Valid template with {{ config.workflow }}",
            context_injection=[{"test": "{{ config.version }}"}]
        )
        
        issues = self.engine.validate_template(valid_config)
        assert len(issues) == 0
        
        # Invalid template with syntax error
        invalid_config = PromptConfig(
            system_prompt="Invalid template with {{ unclosed"
        )
        
        issues = self.engine.validate_template(invalid_config)
        assert len(issues) > 0
        assert any("template error" in issue.lower() for issue in issues)
    
    def test_get_template_variables(self):
        """Test extracting template variables"""
        prompt_config = PromptConfig(
            system_prompt="Using {{ config.workflow }} and {{ user_description }}",
            context_injection=[{"metadata": "{{ input_metadata.dem_path }}"}],
            output_format="Format for {{ config.version }}"
        )
        
        variables = self.engine.get_template_variables(prompt_config)
        
        # Should find all template variables
        expected_vars = {"config", "user_description", "input_metadata"}
        assert all(var in variables for var in expected_vars)
    
    def test_preview_prompt(self):
        """Test prompt preview generation"""
        prompt_config = PromptConfig(
            system_prompt="Analyzing {{ config.workflow }} workflow",
            context_injection=[{"inputs": "{{ input_files | to_json }}"}]
        )
        
        preview = self.engine.preview_prompt(prompt_config)
        
        assert "SYSTEM PROMPT" in preview
        assert "CONTEXT VARIABLES" in preview
        assert "sample-workflow" in preview  # From default sample data


class TestPromptDebugger:
    """Test PromptDebugger functionality"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.workflow_path = Path(self.temp_dir)
        self.engine = PromptEngine(self.workflow_path)
        self.debugger = PromptDebugger(self.engine)
    
    def test_analyze_template(self):
        """Test template analysis"""
        prompt_config = PromptConfig(
            system_prompt="A good system prompt with detailed instructions for {{ config.workflow }}",
            context_injection=[
                {"config": "{{ config }}"},
                {"metadata": "{{ input_metadata }}"}
            ],
            safety={"allowed_commands": ["gdalinfo"]},
            output_format="JSON format"
        )
        
        analysis = self.debugger.analyze_template(prompt_config)
        
        assert "validation_issues" in analysis
        assert "template_variables" in analysis
        assert "context_injection_count" in analysis
        assert "has_output_format" in analysis
        assert "has_safety_constraints" in analysis
        assert "system_prompt_length" in analysis
        assert "warnings" in analysis
        
        assert analysis["context_injection_count"] == 2
        assert analysis["has_output_format"] is True
        assert analysis["has_safety_constraints"] is True
        assert analysis["system_prompt_length"] > 0
    
    def test_analyze_template_warnings(self):
        """Test template analysis with warnings"""
        # Create problematic template
        prompt_config = PromptConfig(
            system_prompt="Short",  # Too short
            context_injection=[],   # No context injection
            safety={},             # No safety constraints
            output_format=None     # No output format
        )
        
        analysis = self.debugger.analyze_template(prompt_config)
        
        warnings = analysis["warnings"]
        
        assert any("short" in warning.lower() for warning in warnings)
        assert any("safety" in warning.lower() for warning in warnings)
        assert any("output format" in warning.lower() for warning in warnings)
    
    def test_test_with_sample_data(self):
        """Test template with sample data"""
        prompt_config = PromptConfig(
            system_prompt="Processing {{ config.workflow }} with {{ config.version }}"
        )
        
        test_data = {
            "config": {"workflow": "test-workflow", "version": "1.0"},
            "metadata": {"dem_path": {"type": "raster"}},
            "description": "Test description"
        }
        
        result = self.debugger.test_with_sample_data(prompt_config, test_data)
        
        assert result["success"] is True
        assert "generated_prompt" in result
        assert result["generated_prompt"].system_prompt == "Processing test-workflow with 1.0"
    
    def test_test_with_invalid_template(self):
        """Test template with invalid syntax"""
        prompt_config = PromptConfig(
            system_prompt="Invalid template {{ unclosed"
        )
        
        test_data = {"config": {"workflow": "test"}}
        
        result = self.debugger.test_with_sample_data(prompt_config, test_data)
        
        assert result["success"] is False
        assert "error" in result
        assert "error_type" in result


@pytest.fixture
def sample_prompt_config():
    """Create a sample prompt configuration for testing"""
    return PromptConfig(
        system_prompt="""
You are a geospatial analysis expert. Process the {{ config.workflow }} workflow.

Input data: {{ input_metadata | format_metadata }}
Parameters: {{ config.parameters | to_json }}
Goal: {{ user_description | default('No specific goal provided') }}
""".strip(),
        context_injection=[
            {"workflow_info": "{{ config.workflow }} v{{ config.version }}"},
            {"input_summary": "{{ input_files | to_json }}"}
        ],
        safety={
            "allowed_commands": ["gdalinfo", "gdal_translate", "gdalwarp"],
            "forbidden_patterns": ["rm", "sudo", "wget"]
        },
        output_format="Generate JSON array of workflow steps"
    )


def test_prompt_engine_integration(sample_prompt_config):
    """Integration test for prompt engine"""
    with tempfile.TemporaryDirectory() as temp_dir:
        workflow_path = Path(temp_dir)
        engine = PromptEngine(workflow_path)
        
        context = PromptContext(
            workflow_config={
                "workflow": "watershed-analysis",
                "version": "1.0",
                "parameters": {"threshold": 1000}
            },
            input_metadata={
                "dem_path": {"type": "raster", "width": 1000, "height": 1000}
            },
            user_description="Delineate watershed boundaries"
        )
        
        result = engine.generate_prompt(sample_prompt_config, context)
        
        assert "watershed-analysis" in result.system_prompt
        assert "Delineate watershed boundaries" in result.system_prompt
        assert "threshold" in result.context_variables["workflow_info"] or "threshold" in str(result.context_variables)
        assert len(result.safety_constraints["allowed_commands"]) == 3