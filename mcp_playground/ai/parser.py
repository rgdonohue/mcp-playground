"""JSON output parsing and validation for AI-generated workflows"""

import json
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Any, Union
import jsonschema
from jsonschema import validate, ValidationError

from mcp_playground.core.validation import WorkflowValidator, ValidationResult, ValidationIssue, ValidationLevel


@dataclass
class ParsedWorkflow:
    """Parsed and validated AI workflow"""
    workflow_steps: List[Dict[str, Any]]
    estimated_duration: str
    resource_requirements: Dict[str, Any]
    prerequisites: Optional[List[str]] = None
    validation_checks: Optional[List[str]] = None
    output_summary: Optional[Dict[str, Any]] = None
    troubleshooting: Optional[Dict[str, Any]] = None
    
    @property
    def step_count(self) -> int:
        return len(self.workflow_steps)
    
    @property
    def commands(self) -> List[str]:
        return [step.get('command', '') for step in self.workflow_steps]


@dataclass
class ParseResult:
    """Result of parsing AI output"""
    success: bool
    parsed_workflow: Optional[ParsedWorkflow] = None
    raw_content: Optional[str] = None
    extraction_method: Optional[str] = None
    parsing_errors: Optional[List[str]] = None
    validation_result: Optional[ValidationResult] = None


class AIOutputParser:
    """Parses and validates AI-generated workflow JSON"""
    
    def __init__(self):
        self.validator = WorkflowValidator()
        
        # JSON extraction patterns
        self.json_patterns = [
            r'```json\s*(\{.*?\})\s*```',  # JSON code blocks
            r'```\s*(\{.*?\})\s*```',      # Generic code blocks
            r'(\{[^{}]*"workflow_steps"[^{}]*\{.*?\}[^{}]*\})',  # Direct JSON objects
            r'(\{.*?\})',  # Any JSON-like object
        ]
    
    def parse_workflow(self, ai_output: str, schema: Optional[Dict[str, Any]] = None) -> ParseResult:
        """Parse AI output and extract valid workflow JSON"""
        
        # Step 1: Extract JSON from AI output
        extracted_json, method = self._extract_json(ai_output)
        
        if not extracted_json:
            return ParseResult(
                success=False,
                raw_content=ai_output,
                parsing_errors=["No valid JSON found in AI output"]
            )
        
        # Step 2: Parse JSON
        try:
            workflow_data = json.loads(extracted_json)
        except json.JSONDecodeError as e:
            return ParseResult(
                success=False,
                raw_content=ai_output,
                extraction_method=method,
                parsing_errors=[f"JSON parsing error: {str(e)}"]
            )
        
        # Step 3: Validate schema if provided
        if schema:
            try:
                validate(instance=workflow_data, schema=schema)
            except ValidationError as e:
                return ParseResult(
                    success=False,
                    raw_content=ai_output,
                    extraction_method=method,
                    parsing_errors=[f"Schema validation error: {str(e)}"]
                )
        
        # Step 4: Create ParsedWorkflow object
        try:
            parsed_workflow = self._create_parsed_workflow(workflow_data)
        except Exception as e:
            return ParseResult(
                success=False,
                raw_content=ai_output,
                extraction_method=method,
                parsing_errors=[f"Workflow creation error: {str(e)}"]
            )
        
        # Step 5: Validate workflow safety and structure
        validation_result = self._validate_workflow_safety(parsed_workflow)
        
        return ParseResult(
            success=True,
            parsed_workflow=parsed_workflow,
            raw_content=ai_output,
            extraction_method=method,
            validation_result=validation_result
        )
    
    def _extract_json(self, text: str) -> tuple[Optional[str], Optional[str]]:
        """Extract JSON from AI output using multiple strategies"""
        
        # Clean the text
        text = text.strip()
        
        # Strategy 1: Look for JSON code blocks
        for pattern in self.json_patterns[:2]:  # Code block patterns
            matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)
            if matches:
                json_text = matches[0].strip()
                if self._is_valid_json_structure(json_text):
                    return json_text, "code_block"
        
        # Strategy 2: Look for direct JSON objects
        for pattern in self.json_patterns[2:]:  # Direct JSON patterns
            matches = re.findall(pattern, text, re.DOTALL)
            for match in matches:
                json_text = match.strip()
                if self._is_valid_json_structure(json_text) and self._has_workflow_structure(json_text):
                    return json_text, "direct_extraction"
        
        # Strategy 3: Try to find JSON by looking for workflow_steps
        workflow_match = re.search(
            r'(\{[^{}]*"workflow_steps"\s*:\s*\[[^\[\]]*\{.*?\}[^\[\]]*\][^{}]*\})',
            text,
            re.DOTALL
        )
        if workflow_match:
            json_text = workflow_match.group(1)
            if self._is_valid_json_structure(json_text):
                return json_text, "workflow_steps_pattern"
        
        # Strategy 4: Try to extract from the start/end if it looks like JSON
        if text.startswith('{') and text.endswith('}'):
            if self._is_valid_json_structure(text):
                return text, "full_text"
        
        # Strategy 5: Look for JSON within text
        json_start = text.find('{')
        json_end = text.rfind('}')
        if json_start != -1 and json_end != -1 and json_end > json_start:
            potential_json = text[json_start:json_end + 1]
            if self._is_valid_json_structure(potential_json) and self._has_workflow_structure(potential_json):
                return potential_json, "substring_extraction"
        
        return None, None
    
    def _is_valid_json_structure(self, text: str) -> bool:
        """Check if text has valid JSON structure"""
        try:
            json.loads(text)
            return True
        except (json.JSONDecodeError, TypeError):
            return False
    
    def _has_workflow_structure(self, json_text: str) -> bool:
        """Check if JSON contains expected workflow structure"""
        try:
            data = json.loads(json_text)
            return (
                isinstance(data, dict) and
                'workflow_steps' in data and
                isinstance(data['workflow_steps'], list) and
                len(data['workflow_steps']) > 0
            )
        except:
            return False
    
    def _create_parsed_workflow(self, workflow_data: Dict[str, Any]) -> ParsedWorkflow:
        """Create ParsedWorkflow object from validated JSON data"""
        
        # Required fields
        workflow_steps = workflow_data['workflow_steps']
        estimated_duration = workflow_data.get('estimated_duration', 'Unknown')
        resource_requirements = workflow_data.get('resource_requirements', {})
        
        # Optional fields
        prerequisites = workflow_data.get('prerequisites')
        validation_checks = workflow_data.get('validation_checks')
        output_summary = workflow_data.get('output_summary')
        troubleshooting = workflow_data.get('troubleshooting')
        
        # Validate and clean workflow steps
        cleaned_steps = []
        for i, step in enumerate(workflow_steps):
            if not isinstance(step, dict):
                raise ValueError(f"Step {i + 1} is not a valid object")
            
            # Ensure required step fields
            if 'step' not in step:
                step['step'] = i + 1
            if 'name' not in step or not step['name']:
                step['name'] = f"Step {i + 1}"
            if 'description' not in step or not step['description']:
                step['description'] = "Processing step"
            if 'command' not in step or not step['command']:
                raise ValueError(f"Step {i + 1} missing required command")
            
            cleaned_steps.append(step)
        
        return ParsedWorkflow(
            workflow_steps=cleaned_steps,
            estimated_duration=str(estimated_duration),
            resource_requirements=resource_requirements,
            prerequisites=prerequisites,
            validation_checks=validation_checks,
            output_summary=output_summary,
            troubleshooting=troubleshooting
        )
    
    def _validate_workflow_safety(self, parsed_workflow: ParsedWorkflow) -> ValidationResult:
        """Validate workflow for safety and executability"""
        
        issues = []
        
        # Validate each command
        for i, step in enumerate(parsed_workflow.workflow_steps):
            command = step.get('command', '')
            
            if not command:
                issues.append(ValidationIssue(
                    level=ValidationLevel.ERROR,
                    category="workflow",
                    message=f"Step {i + 1} has empty command",
                    component=f"step_{i + 1}",
                    suggestion="Provide a valid command for this step"
                ))
                continue
            
            # Validate command safety
            command_result = self.validator.validate_command_safety(command)
            if not command_result.is_valid:
                for issue in command_result.issues:
                    # Add step context to the issue
                    step_issue = ValidationIssue(
                        level=issue.level,
                        category="command_safety",
                        message=f"Step {i + 1} ({step.get('name', 'Unnamed')}): {issue.message}",
                        component=f"step_{i + 1}",
                        suggestion=issue.suggestion
                    )
                    issues.append(step_issue)
        
        # Validate workflow structure
        if not parsed_workflow.workflow_steps:
            issues.append(ValidationIssue(
                level=ValidationLevel.ERROR,
                category="workflow",
                message="Workflow has no steps",
                suggestion="Add at least one processing step"
            ))
        
        # Check for required information
        if not parsed_workflow.estimated_duration or parsed_workflow.estimated_duration == 'Unknown':
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                category="workflow",
                message="No estimated duration provided",
                suggestion="Provide realistic time estimates"
            ))
        
        if not parsed_workflow.resource_requirements:
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                category="workflow",
                message="No resource requirements specified",
                suggestion="Specify memory, disk, and CPU requirements"
            ))
        
        # Calculate score
        error_count = len([i for i in issues if i.level == ValidationLevel.ERROR])
        critical_count = len([i for i in issues if i.level == ValidationLevel.CRITICAL])
        warning_count = len([i for i in issues if i.level == ValidationLevel.WARNING])
        
        score = max(0, 100 - (critical_count * 40) - (error_count * 20) - (warning_count * 5))
        
        return ValidationResult(
            is_valid=(error_count == 0 and critical_count == 0),
            issues=issues,
            score=score
        )
    
    def repair_workflow(self, parsed_workflow: ParsedWorkflow) -> ParsedWorkflow:
        """Attempt to repair common issues in parsed workflows"""
        
        repaired_steps = []
        
        for i, step in enumerate(parsed_workflow.workflow_steps):
            repaired_step = step.copy()
            
            # Ensure step numbering
            repaired_step['step'] = i + 1
            
            # Clean up command
            command = repaired_step.get('command', '').strip()
            if command:
                # Remove dangerous patterns
                command = re.sub(r'\s*&&\s*rm\s+.*', '', command)  # Remove rm chains
                command = re.sub(r'\s*;\s*sudo\s+.*', '', command)  # Remove sudo chains
                repaired_step['command'] = command
            
            # Ensure basic fields
            if not repaired_step.get('name'):
                repaired_step['name'] = f"Processing Step {i + 1}"
            
            if not repaired_step.get('description'):
                repaired_step['description'] = f"Execute: {command[:50]}..."
            
            # Add default inputs/outputs if missing
            if 'inputs' not in repaired_step:
                repaired_step['inputs'] = []
            
            if 'outputs' not in repaired_step:
                repaired_step['outputs'] = []
            
            repaired_steps.append(repaired_step)
        
        # Return repaired workflow
        return ParsedWorkflow(
            workflow_steps=repaired_steps,
            estimated_duration=parsed_workflow.estimated_duration or "Variable",
            resource_requirements=parsed_workflow.resource_requirements or {
                "memory": "2-4 GB",
                "disk_space": "Variable",
                "cpu_cores": "1-4 cores"
            },
            prerequisites=parsed_workflow.prerequisites,
            validation_checks=parsed_workflow.validation_checks,
            output_summary=parsed_workflow.output_summary,
            troubleshooting=parsed_workflow.troubleshooting
        )
    
    def format_workflow_summary(self, parsed_workflow: ParsedWorkflow) -> str:
        """Format workflow as human-readable summary"""
        
        lines = [
            f"# Workflow Summary",
            f"",
            f"**Steps**: {parsed_workflow.step_count}",
            f"**Estimated Duration**: {parsed_workflow.estimated_duration}",
            f"",
            f"## Processing Steps",
            f""
        ]
        
        for step in parsed_workflow.workflow_steps:
            lines.extend([
                f"### {step.get('step', '?')}. {step.get('name', 'Unnamed Step')}",
                f"",
                f"**Description**: {step.get('description', 'No description')}",
                f"",
                f"**Command**: `{step.get('command', 'No command')}`",
                f""
            ])
            
            if step.get('inputs'):
                lines.extend([
                    f"**Inputs**: {', '.join(step['inputs'])}",
                    f""
                ])
            
            if step.get('outputs'):
                lines.extend([
                    f"**Outputs**: {', '.join(step['outputs'])}",
                    f""
                ])
            
            lines.append("---")
            lines.append("")
        
        # Add resource requirements
        if parsed_workflow.resource_requirements:
            lines.extend([
                f"## Resource Requirements",
                f""
            ])
            
            for key, value in parsed_workflow.resource_requirements.items():
                lines.append(f"- **{key.replace('_', ' ').title()}**: {value}")
            
            lines.append("")
        
        return '\n'.join(lines)