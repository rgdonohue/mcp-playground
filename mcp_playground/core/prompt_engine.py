"""Prompt template engine for dynamic workflow generation"""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, Optional, List
import json
from datetime import datetime

from jinja2 import Environment, FileSystemLoader, BaseLoader, DictLoader
from jinja2.exceptions import TemplateError

from mcp_playground.core.workflow import Workflow, PromptConfig


@dataclass
class PromptContext:
    """Context variables for prompt generation"""
    workflow_config: Dict[str, Any]
    input_metadata: Dict[str, Any]
    user_description: Optional[str] = None
    timestamp: Optional[str] = None
    execution_id: Optional[str] = None


@dataclass
class GeneratedPrompt:
    """A complete generated prompt ready for AI execution"""
    system_prompt: str
    context_variables: Dict[str, Any]
    safety_constraints: Dict[str, Any]
    output_format: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class PromptEngine:
    """Engine for generating AI prompts from templates and context"""
    
    def __init__(self, workflow_path: Path):
        self.workflow_path = Path(workflow_path)
        self.template_env = Environment(
            loader=FileSystemLoader(str(workflow_path)),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True
        )
        
        # Add custom filters
        self.template_env.filters.update({
            'to_json': self._to_json_filter,
            'format_metadata': self._format_metadata_filter,
            'safe_string': self._safe_string_filter
        })
    
    def generate_prompt(
        self,
        prompt_config: PromptConfig,
        context: PromptContext
    ) -> GeneratedPrompt:
        """Generate a complete prompt from template and context"""
        
        # Prepare template variables
        template_vars = {
            'config': context.workflow_config,
            'input_files': context.input_metadata,
            'input_metadata': context.input_metadata,
            'dem_metadata': context.input_metadata.get('dem_path', {}),
            'user_description': context.user_description or "No description provided",
            'timestamp': context.timestamp or datetime.now().isoformat(),
            'execution_id': context.execution_id or "unknown"
        }
        
        # Add workflow-specific variables
        if 'inputs' in context.workflow_config:
            template_vars.update(context.workflow_config['inputs'])
        
        if 'parameters' in context.workflow_config:
            template_vars.update(context.workflow_config['parameters'])
        
        try:
            # Render system prompt
            system_template = self.template_env.from_string(prompt_config.system_prompt)
            system_prompt = system_template.render(**template_vars)
            
            # Process context injection variables
            context_variables = {}
            if prompt_config.context_injection:
                for injection in prompt_config.context_injection:
                    for key, template_str in injection.items():
                        try:
                            # Render the template string
                            value_template = self.template_env.from_string(template_str)
                            rendered_value = value_template.render(**template_vars)
                            context_variables[key] = rendered_value
                        except TemplateError as e:
                            # If template rendering fails, use the original string
                            context_variables[key] = template_str
            
            # Prepare safety constraints
            safety_constraints = prompt_config.safety or {}
            
            # Render output format if specified
            output_format = None
            if prompt_config.output_format:
                format_template = self.template_env.from_string(prompt_config.output_format)
                output_format = format_template.render(**template_vars)
            
            return GeneratedPrompt(
                system_prompt=system_prompt,
                context_variables=context_variables,
                safety_constraints=safety_constraints,
                output_format=output_format,
                metadata={
                    'generation_time': datetime.now().isoformat(),
                    'template_variables': list(template_vars.keys()),
                    'workflow_path': str(self.workflow_path)
                }
            )
            
        except TemplateError as e:
            raise ValueError(f"Template rendering failed: {str(e)}")
    
    def validate_template(self, prompt_config: PromptConfig) -> List[str]:
        """Validate prompt template syntax and required variables"""
        issues = []
        
        try:
            # Test system prompt template
            self.template_env.from_string(prompt_config.system_prompt)
        except TemplateError as e:
            issues.append(f"System prompt template error: {str(e)}")
        
        # Test context injection templates
        if prompt_config.context_injection:
            for i, injection in enumerate(prompt_config.context_injection):
                for key, template_str in injection.items():
                    try:
                        self.template_env.from_string(template_str)
                    except TemplateError as e:
                        issues.append(f"Context injection {i} '{key}' template error: {str(e)}")
        
        # Test output format template
        if prompt_config.output_format:
            try:
                self.template_env.from_string(prompt_config.output_format)
            except TemplateError as e:
                issues.append(f"Output format template error: {str(e)}")
        
        return issues
    
    def get_template_variables(self, prompt_config: PromptConfig) -> List[str]:
        """Extract all variables used in prompt templates"""
        variables = set()
        
        # Get variables from system prompt
        try:
            system_template = self.template_env.from_string(prompt_config.system_prompt)
            variables.update(system_template.environment.get_undeclared_variables(
                system_template.environment.parse(prompt_config.system_prompt)
            ))
        except TemplateError:
            pass
        
        # Get variables from context injection
        if prompt_config.context_injection:
            for injection in prompt_config.context_injection:
                for template_str in injection.values():
                    try:
                        template = self.template_env.from_string(template_str)
                        variables.update(template.environment.get_undeclared_variables(
                            template.environment.parse(template_str)
                        ))
                    except TemplateError:
                        pass
        
        # Get variables from output format
        if prompt_config.output_format:
            try:
                format_template = self.template_env.from_string(prompt_config.output_format)
                variables.update(format_template.environment.get_undeclared_variables(
                    format_template.environment.parse(prompt_config.output_format)
                ))
            except TemplateError:
                pass
        
        return sorted(list(variables))
    
    def preview_prompt(
        self,
        prompt_config: PromptConfig,
        sample_context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate a preview of the prompt with sample data"""
        
        # Use sample context or create default
        if sample_context is None:
            sample_context = {
                'config': {'workflow': 'sample-workflow', 'version': '1.0'},
                'input_files': {'sample_input': {'path': './data/sample.tif', 'exists': True}},
                'input_metadata': {'sample_input': {'type': 'raster', 'width': 1000, 'height': 1000}},
                'user_description': 'Sample workflow description',
                'timestamp': datetime.now().isoformat(),
                'execution_id': 'preview-12345'
            }
        
        try:
            # Create a temporary context
            context = PromptContext(
                workflow_config=sample_context.get('config', {}),
                input_metadata=sample_context.get('input_metadata', {}),
                user_description=sample_context.get('user_description'),
                timestamp=sample_context.get('timestamp'),
                execution_id=sample_context.get('execution_id')
            )
            
            generated = self.generate_prompt(prompt_config, context)
            
            # Format preview
            preview = f"""
=== SYSTEM PROMPT ===
{generated.system_prompt}

=== CONTEXT VARIABLES ===
{json.dumps(generated.context_variables, indent=2)}

=== SAFETY CONSTRAINTS ===
{json.dumps(generated.safety_constraints, indent=2)}
"""
            
            if generated.output_format:
                preview += f"""
=== OUTPUT FORMAT ===
{generated.output_format}
"""
            
            return preview.strip()
            
        except Exception as e:
            return f"Preview generation failed: {str(e)}"
    
    def _to_json_filter(self, value: Any) -> str:
        """Jinja2 filter to convert value to JSON string"""
        try:
            return json.dumps(value, indent=2, default=str)
        except (TypeError, ValueError):
            return str(value)
    
    def _format_metadata_filter(self, metadata: Dict[str, Any]) -> str:
        """Jinja2 filter to format metadata nicely"""
        if not isinstance(metadata, dict):
            return str(metadata)
        
        formatted = []
        for key, value in metadata.items():
            if isinstance(value, dict):
                formatted.append(f"{key}: {json.dumps(value, indent=2)}")
            else:
                formatted.append(f"{key}: {value}")
        
        return "\n".join(formatted)
    
    def _safe_string_filter(self, value: Any) -> str:
        """Jinja2 filter to safely convert value to string"""
        if value is None:
            return ""
        try:
            return str(value)
        except (TypeError, ValueError):
            return repr(value)


class PromptDebugger:
    """Debugging utilities for prompt templates"""
    
    def __init__(self, prompt_engine: PromptEngine):
        self.engine = prompt_engine
    
    def analyze_template(self, prompt_config: PromptConfig) -> Dict[str, Any]:
        """Comprehensive analysis of a prompt template"""
        
        analysis = {
            'validation_issues': self.engine.validate_template(prompt_config),
            'template_variables': self.engine.get_template_variables(prompt_config),
            'context_injection_count': len(prompt_config.context_injection) if prompt_config.context_injection else 0,
            'has_output_format': bool(prompt_config.output_format),
            'has_safety_constraints': bool(prompt_config.safety),
            'system_prompt_length': len(prompt_config.system_prompt)
        }
        
        # Check for common issues
        warnings = []
        
        if analysis['system_prompt_length'] < 50:
            warnings.append("System prompt seems very short")
        
        if analysis['system_prompt_length'] > 2000:
            warnings.append("System prompt is quite long, consider breaking it down")
        
        if not analysis['has_safety_constraints']:
            warnings.append("No safety constraints defined")
        
        if not analysis['has_output_format']:
            warnings.append("No output format specified")
        
        required_vars = ['config', 'input_metadata']
        missing_vars = [var for var in required_vars if var not in analysis['template_variables']]
        if missing_vars:
            warnings.extend([f"Missing common variable: {var}" for var in missing_vars])
        
        analysis['warnings'] = warnings
        
        return analysis
    
    def test_with_sample_data(
        self,
        prompt_config: PromptConfig,
        test_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Test template with specific sample data"""
        
        try:
            context = PromptContext(
                workflow_config=test_data.get('config', {}),
                input_metadata=test_data.get('metadata', {}),
                user_description=test_data.get('description'),
                timestamp=test_data.get('timestamp'),
                execution_id=test_data.get('execution_id')
            )
            
            generated = self.engine.generate_prompt(prompt_config, context)
            
            return {
                'success': True,
                'generated_prompt': generated,
                'system_prompt_length': len(generated.system_prompt),
                'context_variable_count': len(generated.context_variables)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': type(e).__name__
            }