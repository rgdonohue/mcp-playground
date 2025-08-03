"""Comprehensive validation and error handling for MCP Playground"""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Dict, Any, Optional, Union, Callable
import re
import yaml
import json
from enum import Enum

from mcp_playground.core.workflow import Workflow, WorkflowConfig, PromptConfig


class ValidationLevel(Enum):
    """Validation severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class ValidationIssue:
    """A single validation issue"""
    level: ValidationLevel
    category: str
    message: str
    component: Optional[str] = None
    location: Optional[str] = None
    suggestion: Optional[str] = None
    code: Optional[str] = None


@dataclass
class ValidationResult:
    """Complete validation result"""
    is_valid: bool
    issues: List[ValidationIssue]
    score: float  # 0-100, higher is better
    
    @property
    def errors(self) -> List[ValidationIssue]:
        return [i for i in self.issues if i.level == ValidationLevel.ERROR]
    
    @property
    def warnings(self) -> List[ValidationIssue]:
        return [i for i in self.issues if i.level == ValidationLevel.WARNING]
    
    @property
    def critical_issues(self) -> List[ValidationIssue]:
        return [i for i in self.issues if i.level == ValidationLevel.CRITICAL]


class WorkflowValidator:
    """Comprehensive workflow validation"""
    
    def __init__(self):
        self.safe_commands = {
            # GDAL tools
            "gdalinfo", "gdal_translate", "gdalwarp", "gdal_calc.py",
            "gdaldem", "gdal_merge.py", "gdalbuildvrt", "gdal_grid",
            "gdal_rasterize", "gdal_polygonize.py", "gdal_proximity.py",
            
            # OGR tools
            "ogrinfo", "ogr2ogr", "ogrmerge.py", "ogrtindex",
            
            # TauDEM tools
            "pitremove", "dinfflowdir", "d8flowdir", "areadinf", "aread8",
            "threshold", "streamnet", "moveoutletstostreams", "gagewatershed",
            "gridnet", "connectdown", "dropanalysis",
            
            # Python and system
            "python3", "python", "mpiexec", "mkdir", "cp", "mv", "echo",
            "touch", "ls", "cat", "head", "tail", "wc", "grep", "awk", "sed"
        }
        
        self.dangerous_patterns = [
            r"rm\s+-rf",  # Recursive removal
            r"sudo\s+",   # Privilege escalation
            r"wget\s+",   # Network downloads
            r"curl\s+",   # Network requests
            r"ssh\s+",    # Remote access
            r"scp\s+",    # File transfer
            r"\.\./",     # Directory traversal
            r"/tmp/",     # Temporary directory access
            r"/var/",     # System directory access
            r"~/",        # Home directory access
            r">\s*/dev/", # Device access
            r"\|\s*sh",   # Shell piping
            r"eval\s+",   # Code evaluation
            r"exec\s+",   # Command execution
        ]
    
    def validate_workflow(self, workflow: Workflow, workflow_path: Path) -> ValidationResult:
        """Comprehensive workflow validation"""
        issues = []
        
        # Validate configuration
        issues.extend(self._validate_config(workflow.config))
        
        # Validate prompt template
        issues.extend(self._validate_prompt(workflow.prompt))
        
        # Validate file structure
        issues.extend(self._validate_file_structure(workflow_path))
        
        # Validate inputs
        issues.extend(self._validate_inputs(workflow, workflow_path))
        
        # Validate outputs
        issues.extend(self._validate_outputs(workflow, workflow_path))
        
        # Validate AI configuration
        issues.extend(self._validate_ai_config(workflow.config.ai))
        
        # Calculate validation score
        score = self._calculate_score(issues)
        
        # Determine if workflow is valid
        has_critical = any(i.level == ValidationLevel.CRITICAL for i in issues)
        has_errors = any(i.level == ValidationLevel.ERROR for i in issues)
        is_valid = not (has_critical or has_errors)
        
        return ValidationResult(
            is_valid=is_valid,
            issues=issues,
            score=score
        )
    
    def validate_command_safety(self, command: str) -> ValidationResult:
        """Validate command safety"""
        issues = []
        
        # Extract base command
        base_command = command.strip().split()[0] if command.strip() else ""
        
        # Check if command is in safe list
        if base_command and base_command not in self.safe_commands:
            issues.append(ValidationIssue(
                level=ValidationLevel.ERROR,
                category="security",
                message=f"Command '{base_command}' not in approved safe commands list",
                component="command",
                suggestion=f"Use approved commands: {', '.join(sorted(self.safe_commands))}"
            ))
        
        # Check for dangerous patterns
        for pattern in self.dangerous_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                issues.append(ValidationIssue(
                    level=ValidationLevel.CRITICAL,
                    category="security",
                    message=f"Command contains dangerous pattern: {pattern}",
                    component="command",
                    suggestion="Remove dangerous operations and use safe alternatives"
                ))
        
        # Check for path traversal
        if "../" in command or "~/" in command:
            issues.append(ValidationIssue(
                level=ValidationLevel.ERROR,
                category="security",
                message="Command contains path traversal patterns",
                component="command",
                suggestion="Use relative paths within workflow directory only"
            ))
        
        # Check for shell injection risks
        if any(char in command for char in [';', '|', '&', '$', '`']):
            # Allow some safe uses
            safe_shell_chars = re.compile(r'[;&|$`]')
            if safe_shell_chars.search(command):
                # More detailed analysis needed
                if ' && ' in command or ' || ' in command:
                    # Command chaining - potentially okay
                    pass
                elif '|' in command and 'grep' in command:
                    # Piping to grep - potentially okay
                    pass
                else:
                    issues.append(ValidationIssue(
                        level=ValidationLevel.WARNING,
                        category="security",
                        message="Command contains shell metacharacters",
                        component="command",
                        suggestion="Review command for shell injection risks"
                    ))
        
        score = 100 - (len([i for i in issues if i.level == ValidationLevel.ERROR]) * 30) - \
                     (len([i for i in issues if i.level == ValidationLevel.CRITICAL]) * 50)
        
        return ValidationResult(
            is_valid=not any(i.level in [ValidationLevel.ERROR, ValidationLevel.CRITICAL] for i in issues),
            issues=issues,
            score=max(0, score)
        )
    
    def _validate_config(self, config: WorkflowConfig) -> List[ValidationIssue]:
        """Validate workflow configuration"""
        issues = []
        
        # Required fields
        if not config.workflow:
            issues.append(ValidationIssue(
                ValidationLevel.ERROR, "config", "Workflow name is required",
                "workflow", suggestion="Add workflow name in config.yaml"
            ))
        
        if not config.version:
            issues.append(ValidationIssue(
                ValidationLevel.ERROR, "config", "Version is required",
                "version", suggestion="Add version in config.yaml"
            ))
        
        # Workflow name validation
        if config.workflow and not re.match(r'^[a-z0-9-_]+$', config.workflow):
            issues.append(ValidationIssue(
                ValidationLevel.WARNING, "config", 
                "Workflow name should contain only lowercase letters, numbers, hyphens, and underscores",
                "workflow", suggestion="Use kebab-case naming convention"
            ))
        
        # Version format validation
        if config.version and not re.match(r'^\d+\.\d+(\.\d+)?$', config.version):
            issues.append(ValidationIssue(
                ValidationLevel.WARNING, "config", 
                "Version should follow semantic versioning (e.g., 1.0.0)",
                "version", suggestion="Use format: major.minor.patch"
            ))
        
        # Check for empty inputs
        if not config.inputs:
            issues.append(ValidationIssue(
                ValidationLevel.WARNING, "config", "No inputs defined",
                "inputs", suggestion="Define input files in config.yaml"
            ))
        
        # Validate input paths
        for input_name, input_path in config.inputs.items():
            if isinstance(input_path, str):
                if input_path.startswith('/'):
                    issues.append(ValidationIssue(
                        ValidationLevel.ERROR, "config", 
                        f"Input '{input_name}' uses absolute path",
                        "inputs", suggestion="Use relative paths starting with './' "
                    ))
                elif not input_path.startswith('./'):
                    issues.append(ValidationIssue(
                        ValidationLevel.WARNING, "config", 
                        f"Input '{input_name}' should start with './'",
                        "inputs", suggestion="Use explicit relative paths like './data/file.tif'"
                    ))
        
        return issues
    
    def _validate_prompt(self, prompt: PromptConfig) -> List[ValidationIssue]:
        """Validate prompt configuration"""
        issues = []
        
        # Required system prompt
        if not prompt.system_prompt or len(prompt.system_prompt.strip()) < 10:
            issues.append(ValidationIssue(
                ValidationLevel.ERROR, "prompt", "System prompt is required and must be substantial",
                "system_prompt", suggestion="Add detailed AI instructions in prompt.yaml"
            ))
        
        # Check prompt length
        if prompt.system_prompt and len(prompt.system_prompt) > 4000:
            issues.append(ValidationIssue(
                ValidationLevel.WARNING, "prompt", "System prompt is very long",
                "system_prompt", suggestion="Consider breaking into sections or using context injection"
            ))
        
        # Validate context injection
        if prompt.context_injection:
            for i, injection in enumerate(prompt.context_injection):
                if not isinstance(injection, dict):
                    issues.append(ValidationIssue(
                        ValidationLevel.ERROR, "prompt", 
                        f"Context injection {i} must be a dictionary",
                        "context_injection"
                    ))
                elif not injection:
                    issues.append(ValidationIssue(
                        ValidationLevel.WARNING, "prompt", 
                        f"Context injection {i} is empty",
                        "context_injection"
                    ))
        
        # Check for safety constraints
        if not prompt.safety:
            issues.append(ValidationIssue(
                ValidationLevel.WARNING, "prompt", "No safety constraints defined",
                "safety", suggestion="Add safety constraints in prompt.yaml"
            ))
        else:
            # Validate safety constraints
            safety = prompt.safety
            if 'allowed_commands' not in safety:
                issues.append(ValidationIssue(
                    ValidationLevel.WARNING, "prompt", "No allowed commands specified",
                    "safety", suggestion="Define allowed_commands in safety section"
                ))
            
            if 'forbidden_patterns' not in safety:
                issues.append(ValidationIssue(
                    ValidationLevel.WARNING, "prompt", "No forbidden patterns specified",
                    "safety", suggestion="Define forbidden_patterns in safety section"
                ))
        
        return issues
    
    def _validate_file_structure(self, workflow_path: Path) -> List[ValidationIssue]:
        """Validate workflow file structure"""
        issues = []
        
        # Required files
        required_files = {
            'config.yaml': 'Workflow configuration',
            'prompt.yaml': 'AI prompt template'
        }
        
        for filename, description in required_files.items():
            file_path = workflow_path / filename
            if not file_path.exists():
                issues.append(ValidationIssue(
                    ValidationLevel.ERROR, "structure", 
                    f"Required file missing: {filename}",
                    filename, suggestion=f"Create {filename} - {description}"
                ))
            elif file_path.stat().st_size == 0:
                issues.append(ValidationIssue(
                    ValidationLevel.ERROR, "structure", 
                    f"Required file is empty: {filename}",
                    filename, suggestion=f"Add content to {filename}"
                ))
        
        # Required directories
        required_dirs = ['data', 'outputs', 'logs']
        for dirname in required_dirs:
            dir_path = workflow_path / dirname
            if not dir_path.exists():
                issues.append(ValidationIssue(
                    ValidationLevel.WARNING, "structure", 
                    f"Recommended directory missing: {dirname}",
                    dirname, suggestion=f"Create {dirname}/ directory"
                ))
        
        # Check for README
        readme_files = list(workflow_path.glob("README*"))
        if not readme_files:
            issues.append(ValidationIssue(
                ValidationLevel.INFO, "structure", "No README file found",
                suggestion="Add README.md to document the workflow"
            ))
        
        return issues
    
    def _validate_inputs(self, workflow: Workflow, workflow_path: Path) -> List[ValidationIssue]:
        """Validate input files and configurations"""
        issues = []
        
        for input_name, input_value in workflow.inputs.items():
            if isinstance(input_value, str) and input_value.startswith('./'):
                # File path input
                file_path = workflow_path / input_value[2:]
                if not file_path.exists():
                    issues.append(ValidationIssue(
                        ValidationLevel.WARNING, "inputs", 
                        f"Input file not found: {input_value}",
                        input_name, suggestion=f"Place input file at {input_value}"
                    ))
                elif file_path.is_dir():
                    issues.append(ValidationIssue(
                        ValidationLevel.ERROR, "inputs", 
                        f"Input path is a directory, not a file: {input_value}",
                        input_name, suggestion="Specify a file path, not a directory"
                    ))
                else:
                    # Check file size
                    file_size = file_path.stat().st_size
                    if file_size == 0:
                        issues.append(ValidationIssue(
                            ValidationLevel.ERROR, "inputs", 
                            f"Input file is empty: {input_value}",
                            input_name
                        ))
                    elif file_size > 1e9:  # 1GB
                        issues.append(ValidationIssue(
                            ValidationLevel.WARNING, "inputs", 
                            f"Input file is very large: {input_value} ({file_size/1e6:.1f}MB)",
                            input_name, suggestion="Consider processing smaller files or using tiling"
                        ))
        
        return issues
    
    def _validate_outputs(self, workflow: Workflow, workflow_path: Path) -> List[ValidationIssue]:
        """Validate output configurations"""
        issues = []
        
        outputs_dir = workflow_path / "outputs"
        
        for output_name, output_path in workflow.outputs.items():
            if isinstance(output_path, str):
                # Check output directory
                if output_path.startswith('./outputs/'):
                    full_path = workflow_path / output_path[2:]
                    if full_path.exists() and full_path.is_dir():
                        issues.append(ValidationIssue(
                            ValidationLevel.ERROR, "outputs", 
                            f"Output path is a directory: {output_path}",
                            output_name, suggestion="Specify a file path for output"
                        ))
                elif not output_path.startswith('./'):
                    issues.append(ValidationIssue(
                        ValidationLevel.WARNING, "outputs", 
                        f"Output should use relative path: {output_path}",
                        output_name, suggestion="Use paths like './outputs/filename'"
                    ))
        
        # Check if outputs directory exists and is writable
        if not outputs_dir.exists():
            issues.append(ValidationIssue(
                ValidationLevel.INFO, "outputs", "Outputs directory will be created",
                suggestion="Directory will be created automatically during execution"
            ))
        
        return issues
    
    def _validate_ai_config(self, ai_config: Dict[str, Any]) -> List[ValidationIssue]:
        """Validate AI configuration"""
        issues = []
        
        # Check model specification
        if 'model' not in ai_config:
            issues.append(ValidationIssue(
                ValidationLevel.WARNING, "ai", "No AI model specified",
                "model", suggestion="Specify model in ai.model field"
            ))
        else:
            model = ai_config['model']
            supported_models = ['gpt-4', 'gpt-3.5-turbo', 'claude-3-sonnet', 'claude-3-haiku']
            if model not in supported_models:
                issues.append(ValidationIssue(
                    ValidationLevel.WARNING, "ai", f"Model '{model}' may not be supported",
                    "model", suggestion=f"Use supported models: {', '.join(supported_models)}"
                ))
        
        # Check temperature
        if 'temperature' in ai_config:
            temp = ai_config['temperature']
            if not isinstance(temp, (int, float)) or temp < 0 or temp > 2:
                issues.append(ValidationIssue(
                    ValidationLevel.WARNING, "ai", "Temperature should be between 0 and 2",
                    "temperature", suggestion="Use temperature between 0.0 (deterministic) and 1.0 (creative)"
                ))
        
        # Check max_tokens
        if 'max_tokens' in ai_config:
            tokens = ai_config['max_tokens']
            if not isinstance(tokens, int) or tokens < 100:
                issues.append(ValidationIssue(
                    ValidationLevel.WARNING, "ai", "max_tokens should be at least 100",
                    "max_tokens", suggestion="Use at least 1000 tokens for complex workflows"
                ))
        
        return issues
    
    def _calculate_score(self, issues: List[ValidationIssue]) -> float:
        """Calculate validation score (0-100)"""
        base_score = 100
        
        penalties = {
            ValidationLevel.CRITICAL: 40,
            ValidationLevel.ERROR: 20,
            ValidationLevel.WARNING: 5,
            ValidationLevel.INFO: 1
        }
        
        total_penalty = sum(penalties.get(issue.level, 0) for issue in issues)
        return max(0, base_score - total_penalty)


class SafetyValidator:
    """Specialized validator for security and safety"""
    
    def __init__(self):
        self.validator = WorkflowValidator()
    
    def validate_workflow_safety(self, workflow: Workflow, workflow_path: Path) -> ValidationResult:
        """Comprehensive safety validation"""
        issues = []
        
        # Check prompt safety constraints
        if not workflow.prompt.safety:
            issues.append(ValidationIssue(
                ValidationLevel.CRITICAL, "safety", "No safety constraints defined",
                suggestion="Add safety constraints to prompt.yaml"
            ))
        else:
            safety = workflow.prompt.safety
            
            # Validate allowed commands
            if 'allowed_commands' in safety:
                for command in safety['allowed_commands']:
                    if command not in self.validator.safe_commands:
                        issues.append(ValidationIssue(
                            ValidationLevel.WARNING, "safety", 
                            f"Command '{command}' not in standard safe list",
                            suggestion="Verify command safety before use"
                        ))
            
            # Check forbidden patterns
            if 'forbidden_patterns' not in safety:
                issues.append(ValidationIssue(
                    ValidationLevel.WARNING, "safety", "No forbidden patterns defined",
                    suggestion="Add forbidden_patterns to prevent dangerous commands"
                ))
        
        # Validate file access patterns
        for input_name, input_path in workflow.inputs.items():
            if isinstance(input_path, str):
                if not input_path.startswith('./'):
                    issues.append(ValidationIssue(
                        ValidationLevel.ERROR, "safety", 
                        f"Input path may allow directory traversal: {input_path}",
                        suggestion="Use relative paths starting with './' only"
                    ))
        
        # Check for dangerous configuration
        ai_config = workflow.config.ai
        if ai_config.get('temperature', 0) > 1.5:
            issues.append(ValidationIssue(
                ValidationLevel.WARNING, "safety", 
                "High temperature may produce unpredictable AI responses",
                suggestion="Use temperature <= 1.0 for production workflows"
            ))
        
        return ValidationResult(
            is_valid=not any(i.level == ValidationLevel.CRITICAL for i in issues),
            issues=issues,
            score=self.validator._calculate_score(issues)
        )