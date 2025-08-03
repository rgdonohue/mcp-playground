"""Tests for validation and error handling"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock

from mcp_playground.core.validation import (
    WorkflowValidator, SafetyValidator, ValidationLevel, ValidationIssue, ValidationResult
)
from mcp_playground.core.workflow import WorkflowConfig, PromptConfig, Workflow


class TestValidationIssue:
    """Test ValidationIssue data class"""
    
    def test_create_issue(self):
        """Test creating a validation issue"""
        issue = ValidationIssue(
            level=ValidationLevel.ERROR,
            category="config",
            message="Test error message",
            component="test_component",
            suggestion="Fix the issue"
        )
        
        assert issue.level == ValidationLevel.ERROR
        assert issue.category == "config"
        assert issue.message == "Test error message"
        assert issue.component == "test_component"
        assert issue.suggestion == "Fix the issue"


class TestValidationResult:
    """Test ValidationResult data class"""
    
    def test_empty_result(self):
        """Test empty validation result"""
        result = ValidationResult(is_valid=True, issues=[], score=100.0)
        
        assert result.is_valid
        assert len(result.issues) == 0
        assert len(result.errors) == 0
        assert len(result.warnings) == 0
        assert len(result.critical_issues) == 0
        assert result.score == 100.0
    
    def test_result_with_issues(self):
        """Test validation result with various issues"""
        issues = [
            ValidationIssue(ValidationLevel.ERROR, "config", "Error message"),
            ValidationIssue(ValidationLevel.WARNING, "prompt", "Warning message"),
            ValidationIssue(ValidationLevel.CRITICAL, "security", "Critical message"),
            ValidationIssue(ValidationLevel.INFO, "structure", "Info message")
        ]
        
        result = ValidationResult(is_valid=False, issues=issues, score=45.0)
        
        assert not result.is_valid
        assert len(result.issues) == 4
        assert len(result.errors) == 1
        assert len(result.warnings) == 1
        assert len(result.critical_issues) == 1
        assert result.score == 45.0


class TestWorkflowValidator:
    """Test WorkflowValidator functionality"""
    
    def setup_method(self):
        """Set up test environment"""
        self.validator = WorkflowValidator()
        self.temp_dir = tempfile.mkdtemp()
        self.workflow_path = Path(self.temp_dir)
    
    def test_validate_command_safety_safe_command(self):
        """Test validation of safe commands"""
        result = self.validator.validate_command_safety("gdalinfo input.tif")
        
        assert result.is_valid
        assert result.score > 90
        assert len(result.issues) == 0
    
    def test_validate_command_safety_unsafe_command(self):
        """Test validation of unsafe commands"""
        result = self.validator.validate_command_safety("rm -rf /")
        
        assert not result.is_valid
        assert result.score < 50
        assert any(issue.level == ValidationLevel.CRITICAL for issue in result.issues)
    
    def test_validate_command_safety_unknown_command(self):
        """Test validation of unknown commands"""
        result = self.validator.validate_command_safety("unknown_tool --option")
        
        assert not result.is_valid
        assert any(issue.level == ValidationLevel.ERROR for issue in result.issues)
        assert any("not in approved safe commands" in issue.message for issue in result.issues)
    
    def test_validate_command_safety_path_traversal(self):
        """Test detection of path traversal attempts"""
        result = self.validator.validate_command_safety("cat ../../../etc/passwd")
        
        assert not result.is_valid
        assert any("path traversal" in issue.message.lower() for issue in result.issues)
    
    def test_validate_workflow_valid(self):
        """Test validation of a valid workflow"""
        # Create valid configuration
        config = WorkflowConfig(
            workflow="test-workflow",
            version="1.0",
            description="Test workflow",
            inputs={"data": "./data/test.tif"},
            parameters={"threshold": 100},
            outputs={"result": "./outputs/result.tif"},
            ai={"model": "gpt-4", "temperature": 0.1}
        )
        
        prompt = PromptConfig(
            system_prompt="You are a geospatial analysis expert with detailed instructions.",
            context_injection=[{"config": "{{ config }}"}],
            safety={
                "allowed_commands": ["gdalinfo", "gdal_translate"],
                "forbidden_patterns": ["rm -rf", "sudo"]
            },
            output_format="JSON format"
        )
        
        workflow = Workflow(
            name="test-workflow",
            version="1.0",
            description="Test workflow",
            config=config,
            prompt=prompt
        )
        
        # Create workflow directory structure
        (self.workflow_path / "data").mkdir()
        (self.workflow_path / "outputs").mkdir()
        (self.workflow_path / "logs").mkdir()
        
        result = self.validator.validate_workflow(workflow, self.workflow_path)
        
        assert result.score > 70  # Should be reasonably good
        # May have some warnings but no errors
        assert len(result.errors) == 0
        assert len(result.critical_issues) == 0
    
    def test_validate_workflow_missing_required_fields(self):
        """Test validation with missing required fields"""
        # Create configuration with missing required fields
        config = WorkflowConfig(
            workflow="",  # Empty workflow name
            version="",   # Empty version
        )
        
        prompt = PromptConfig(
            system_prompt=""  # Empty system prompt
        )
        
        workflow = Workflow(
            name="",
            version="",
            description="",
            config=config,
            prompt=prompt
        )
        
        result = self.validator.validate_workflow(workflow, self.workflow_path)
        
        assert not result.is_valid
        assert len(result.errors) > 0
        assert result.score < 50
    
    def test_validate_workflow_security_issues(self):
        """Test validation with security issues"""
        config = WorkflowConfig(
            workflow="test",
            version="1.0",
            inputs={
                "bad_input": "/absolute/path/file.tif",  # Absolute path
                "traversal_input": "../../../sensitive.txt"  # Path traversal
            }
        )
        
        prompt = PromptConfig(
            system_prompt="Basic prompt",
            safety={}  # No safety constraints
        )
        
        workflow = Workflow(
            name="test",
            version="1.0",
            description="Test",
            config=config,
            prompt=prompt
        )
        
        result = self.validator.validate_workflow(workflow, self.workflow_path)
        
        assert not result.is_valid
        assert any("absolute path" in issue.message.lower() for issue in result.issues)
        assert any("safety" in issue.message.lower() for issue in result.issues)


class TestSafetyValidator:
    """Test SafetyValidator functionality"""
    
    def setup_method(self):
        """Set up test environment"""
        self.validator = SafetyValidator()
        self.temp_dir = tempfile.mkdtemp()
        self.workflow_path = Path(self.temp_dir)
    
    def test_validate_workflow_safety_secure(self):
        """Test validation of secure workflow"""
        config = WorkflowConfig(
            workflow="secure-workflow",
            version="1.0",
            inputs={"data": "./data/input.tif"},
            outputs={"result": "./outputs/result.tif"},
            ai={"model": "gpt-4", "temperature": 0.5}
        )
        
        prompt = PromptConfig(
            system_prompt="Secure AI prompt with safety instructions.",
            safety={
                "allowed_commands": ["gdalinfo", "gdal_translate"],
                "forbidden_patterns": ["rm -rf", "sudo", "wget"]
            }
        )
        
        workflow = Workflow(
            name="secure-workflow",
            version="1.0",
            description="Secure test workflow",
            config=config,
            prompt=prompt
        )
        
        result = self.validator.validate_workflow_safety(workflow, self.workflow_path)
        
        assert result.is_valid
        assert result.score > 80
    
    def test_validate_workflow_safety_insecure(self):
        """Test validation of insecure workflow"""
        config = WorkflowConfig(
            workflow="insecure",
            version="1.0",
            inputs={"data": "/absolute/path.tif"},  # Absolute path
            ai={"temperature": 2.0}  # High temperature
        )
        
        prompt = PromptConfig(
            system_prompt="Basic prompt",
            safety={}  # No safety constraints
        )
        
        workflow = Workflow(
            name="insecure",
            version="1.0", 
            description="Insecure workflow",
            config=config,
            prompt=prompt
        )
        
        result = self.validator.validate_workflow_safety(workflow, self.workflow_path)
        
        assert not result.is_valid
        assert len(result.issues) > 0
        assert any(issue.level == ValidationLevel.CRITICAL for issue in result.issues)


class TestValidationScoring:
    """Test validation scoring system"""
    
    def test_perfect_score(self):
        """Test perfect validation score"""
        validator = WorkflowValidator()
        issues = []  # No issues
        
        score = validator._calculate_score(issues)
        
        assert score == 100
    
    def test_score_with_warnings(self):
        """Test score calculation with warnings"""
        validator = WorkflowValidator()
        issues = [
            ValidationIssue(ValidationLevel.WARNING, "test", "Warning 1"),
            ValidationIssue(ValidationLevel.WARNING, "test", "Warning 2"),
        ]
        
        score = validator._calculate_score(issues)
        
        assert score == 90  # 100 - (2 * 5)
    
    def test_score_with_errors(self):
        """Test score calculation with errors"""
        validator = WorkflowValidator()
        issues = [
            ValidationIssue(ValidationLevel.ERROR, "test", "Error 1"),
            ValidationIssue(ValidationLevel.WARNING, "test", "Warning 1"),
        ]
        
        score = validator._calculate_score(issues)
        
        assert score == 75  # 100 - 20 - 5
    
    def test_score_with_critical_issues(self):
        """Test score calculation with critical issues"""
        validator = WorkflowValidator()
        issues = [
            ValidationIssue(ValidationLevel.CRITICAL, "test", "Critical issue"),
            ValidationIssue(ValidationLevel.ERROR, "test", "Error"),
        ]
        
        score = validator._calculate_score(issues)
        
        assert score == 40  # 100 - 40 - 20
    
    def test_minimum_score(self):
        """Test that score doesn't go below 0"""
        validator = WorkflowValidator()
        issues = [
            ValidationIssue(ValidationLevel.CRITICAL, "test", f"Critical {i}")
            for i in range(10)  # Many critical issues
        ]
        
        score = validator._calculate_score(issues)
        
        assert score == 0  # Should not go below 0


@pytest.fixture
def mock_workflow():
    """Create a mock workflow for testing"""
    config = WorkflowConfig(
        workflow="mock-workflow",
        version="1.0",
        inputs={"data": "./data/test.tif"},
        parameters={"param": "value"},
        outputs={"result": "./outputs/result.tif"}
    )
    
    prompt = PromptConfig(
        system_prompt="Mock AI prompt for testing",
        safety={"allowed_commands": ["gdalinfo"]}
    )
    
    return Workflow(
        name="mock-workflow",
        version="1.0",
        description="Mock workflow for testing",
        config=config,
        prompt=prompt
    )


def test_validator_integration(mock_workflow):
    """Integration test for validation system"""
    with tempfile.TemporaryDirectory() as temp_dir:
        workflow_path = Path(temp_dir)
        
        # Create directory structure
        (workflow_path / "data").mkdir()
        (workflow_path / "outputs").mkdir()
        
        validator = WorkflowValidator()
        result = validator.validate_workflow(mock_workflow, workflow_path)
        
        assert isinstance(result, ValidationResult)
        assert isinstance(result.score, float)
        assert 0 <= result.score <= 100