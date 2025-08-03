"""AI configuration management for MCP Playground"""

import os
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from pathlib import Path

from .models import ModelConfig, ModelType, AIModelManager, MockAIModelManager


@dataclass
class AIConfig:
    """Complete AI configuration"""
    enabled: bool = True
    use_mock: bool = True  # Use mock by default for safety
    default_model: Optional[ModelType] = None
    max_retries: int = 3
    timeout: int = 60
    models: List[ModelConfig] = None
    
    def __post_init__(self):
        if self.models is None:
            self.models = []


class AIConfigManager:
    """Manages AI configuration and model setup"""
    
    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path
        self.config = self._load_config()
    
    def _load_config(self) -> AIConfig:
        """Load AI configuration from environment and files"""
        
        # Check if AI should be disabled
        ai_enabled = os.getenv('MCP_AI_ENABLED', 'true').lower() == 'true'
        use_mock = os.getenv('MCP_AI_USE_MOCK', 'true').lower() == 'true'
        
        if not ai_enabled:
            return AIConfig(enabled=False)
        
        # Load model configurations
        model_configs = []
        
        # OpenAI configuration
        openai_key = os.getenv('OPENAI_API_KEY')
        if openai_key and not use_mock:
            # GPT-4
            model_configs.append(ModelConfig(
                model_type=ModelType.GPT_4,
                api_key=openai_key,
                max_tokens=int(os.getenv('OPENAI_MAX_TOKENS', '3000')),
                temperature=float(os.getenv('OPENAI_TEMPERATURE', '0.1')),
                timeout=int(os.getenv('OPENAI_TIMEOUT', '60'))
            ))
            
            # GPT-3.5 Turbo as fallback
            model_configs.append(ModelConfig(
                model_type=ModelType.GPT_35_TURBO,
                api_key=openai_key,
                max_tokens=int(os.getenv('OPENAI_MAX_TOKENS', '3000')),
                temperature=float(os.getenv('OPENAI_TEMPERATURE', '0.1')),
                timeout=int(os.getenv('OPENAI_TIMEOUT', '60'))
            ))
        
        # Anthropic configuration
        anthropic_key = os.getenv('ANTHROPIC_API_KEY')
        if anthropic_key and not use_mock:
            # Claude 3 Sonnet
            model_configs.append(ModelConfig(
                model_type=ModelType.CLAUDE_3_SONNET,
                api_key=anthropic_key,
                max_tokens=int(os.getenv('ANTHROPIC_MAX_TOKENS', '3000')),
                temperature=float(os.getenv('ANTHROPIC_TEMPERATURE', '0.1')),
                timeout=int(os.getenv('ANTHROPIC_TIMEOUT', '60'))
            ))
            
            # Claude 3 Haiku as fast fallback
            model_configs.append(ModelConfig(
                model_type=ModelType.CLAUDE_3_HAIKU,
                api_key=anthropic_key,
                max_tokens=int(os.getenv('ANTHROPIC_MAX_TOKENS', '3000')),
                temperature=float(os.getenv('ANTHROPIC_TEMPERATURE', '0.1')),
                timeout=int(os.getenv('ANTHROPIC_TIMEOUT', '60'))
            ))
        
        # Determine default model
        default_model = None
        if model_configs:
            default_model_str = os.getenv('MCP_DEFAULT_MODEL', 'gpt-4')
            for config in model_configs:
                if config.model_type.value == default_model_str:
                    default_model = config.model_type
                    break
            
            # Fallback to first available model
            if default_model is None:
                default_model = model_configs[0].model_type
        
        return AIConfig(
            enabled=True,
            use_mock=use_mock,
            default_model=default_model,
            max_retries=int(os.getenv('MCP_AI_MAX_RETRIES', '3')),
            timeout=int(os.getenv('MCP_AI_TIMEOUT', '60')),
            models=model_configs
        )
    
    def create_ai_manager(self) -> AIModelManager:
        """Create appropriate AI model manager based on configuration"""
        
        if not self.config.enabled or self.config.use_mock or not self.config.models:
            return MockAIModelManager()
        
        return AIModelManager(self.config.models)
    
    def get_config_summary(self) -> Dict[str, Any]:
        """Get summary of AI configuration"""
        
        return {
            "enabled": self.config.enabled,
            "use_mock": self.config.use_mock,
            "default_model": self.config.default_model.value if self.config.default_model else None,
            "available_models": [m.model_type.value for m in self.config.models],
            "model_count": len(self.config.models),
            "max_retries": self.config.max_retries,
            "timeout": self.config.timeout
        }
    
    def validate_config(self) -> List[str]:
        """Validate AI configuration and return any issues"""
        
        issues = []
        
        if not self.config.enabled:
            issues.append("AI is disabled")
            return issues
        
        if self.config.use_mock:
            issues.append("Using mock AI (no real API calls)")
            return issues
        
        if not self.config.models:
            issues.append("No AI models configured")
            return issues
        
        # Check API keys
        openai_models = [m for m in self.config.models if m.model_type.value.startswith('gpt')]
        anthropic_models = [m for m in self.config.models if m.model_type.value.startswith('claude')]
        
        if openai_models and not any(m.api_key for m in openai_models):
            issues.append("OpenAI models configured but no API key provided")
        
        if anthropic_models and not any(m.api_key for m in anthropic_models):
            issues.append("Anthropic models configured but no API key provided")
        
        # Check for duplicate models
        model_types = [m.model_type for m in self.config.models]
        if len(model_types) != len(set(model_types)):
            issues.append("Duplicate model configurations found")
        
        return issues
    
    @staticmethod
    def get_setup_instructions() -> str:
        """Get instructions for setting up AI configuration"""
        
        return """
# AI Configuration Setup

To use real AI models instead of mock responses, set the following environment variables:

## Enable Real AI
```bash
export MCP_AI_ENABLED=true
export MCP_AI_USE_MOCK=false
```

## OpenAI Configuration
```bash
export OPENAI_API_KEY="your-openai-api-key"
export OPENAI_MAX_TOKENS=3000
export OPENAI_TEMPERATURE=0.1
export OPENAI_TIMEOUT=60
```

## Anthropic Configuration
```bash
export ANTHROPIC_API_KEY="your-anthropic-api-key"
export ANTHROPIC_MAX_TOKENS=3000
export ANTHROPIC_TEMPERATURE=0.1
export ANTHROPIC_TIMEOUT=60
```

## Model Selection
```bash
export MCP_DEFAULT_MODEL="gpt-4"  # or claude-3-sonnet
export MCP_AI_MAX_RETRIES=3
export MCP_AI_TIMEOUT=60
```

## API Key Setup

### OpenAI
1. Visit https://platform.openai.com/api-keys
2. Create a new API key
3. Set as OPENAI_API_KEY environment variable

### Anthropic
1. Visit https://console.anthropic.com/
2. Create an API key
3. Set as ANTHROPIC_API_KEY environment variable

## Testing Configuration
```bash
# Test with mock AI (safe, no API calls)
mcp-playground run --dry-run

# Test with real AI (requires API keys)
MCP_AI_USE_MOCK=false mcp-playground run
```

## Cost Estimation

Approximate costs per workflow generation:
- GPT-4: $0.03 - $0.15 per workflow
- GPT-3.5-turbo: $0.002 - $0.01 per workflow  
- Claude 3 Sonnet: $0.015 - $0.075 per workflow
- Claude 3 Haiku: $0.001 - $0.005 per workflow

Costs depend on workflow complexity and input data size.
"""


def create_default_ai_manager() -> AIModelManager:
    """Create default AI manager with current environment configuration"""
    config_manager = AIConfigManager()
    return config_manager.create_ai_manager()


def get_ai_status() -> Dict[str, Any]:
    """Get current AI configuration status"""
    config_manager = AIConfigManager()
    
    status = config_manager.get_config_summary()
    status['issues'] = config_manager.validate_config()
    status['setup_required'] = len(status['issues']) > 0
    
    return status