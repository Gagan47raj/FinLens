"""LLM configuration and provider factory.

Reads configuration from environment variables (Master Prompt §9).
Supports switching between Ollama and cloud providers via configuration.
Never hardcodes a specific provider throughout the codebase.
"""

import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.ai.llm.base import LLMProvider


@dataclass
class LLMConfig:
    """LLM configuration loaded from environment variables."""

    # Provider selection
    provider: str = field(default="ollama")
    model: str = field(default="llama3.2")

    # Ollama settings
    ollama_base_url: str = field(default="http://localhost:11434")

    # Cloud LLM settings (only used when provider == 'cloud')
    cloud_api_key: Optional[str] = field(default=None)
    cloud_base_url: Optional[str] = field(default=None)

    # Embedding settings
    embedding_model: str = field(default="nomic-embed-text")
    embedding_provider: str = field(default="ollama")

    # Runtime settings
    timeout: int = field(default=60)
    max_retries: int = field(default=3)
    temperature: float = field(default=0.7)
    max_tokens: Optional[int] = field(default=None)

    # Usage tracking
    usage_tracking_enabled: bool = field(default=True)

    @classmethod
    def from_env(cls) -> "LLMConfig":
        """Load configuration from environment variables."""
        return cls(
            provider=os.getenv("LLM_PROVIDER", "ollama"),
            model=os.getenv("LLM_MODEL", "llama3.2"),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            cloud_api_key=os.getenv("CLOUD_LLM_API_KEY"),
            cloud_base_url=os.getenv("CLOUD_LLM_BASE_URL"),
            embedding_model=os.getenv("EMBEDDING_MODEL", "nomic-embed-text"),
            embedding_provider=os.getenv("EMBEDDING_PROVIDER", "ollama"),
            timeout=int(os.getenv("LLM_TIMEOUT", "60")),
            max_retries=int(os.getenv("LLM_MAX_RETRIES", "3")),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "0")) or None,
            usage_tracking_enabled=os.getenv("LLM_USAGE_TRACKING", "true").lower() == "true",
        )

    def validate(self) -> List[str]:
        """Validate configuration and return list of issues."""
        issues: List[str] = []

        valid_providers = {"ollama", "cloud"}
        if self.provider not in valid_providers:
            issues.append(f"Invalid LLM_PROVIDER '{self.provider}'. Must be one of {valid_providers}")

        if self.provider == "cloud":
            if not self.cloud_api_key:
                issues.append("CLOUD_LLM_API_KEY is required when LLM_PROVIDER=cloud")
            if not self.cloud_base_url:
                issues.append("CLOUD_LLM_BASE_URL is required when LLM_PROVIDER=cloud")

        if self.timeout < 1:
            issues.append("LLM_TIMEOUT must be positive")

        if self.max_retries < 0:
            issues.append("LLM_MAX_RETRIES must be non-negative")

        if not 0 <= self.temperature <= 2:
            issues.append("LLM_TEMPERATURE must be between 0 and 2")

        return issues

    @property
    def is_cloud(self) -> bool:
        """Whether a cloud provider is configured."""
        return self.provider == "cloud"

    @property
    def is_ollama(self) -> bool:
        """Whether Ollama is configured."""
        return self.provider == "ollama"


# Global config instance (set via init_llm_config)
_config: Optional[LLMConfig] = None


def get_llm_config() -> LLMConfig:
    """Get the global LLM configuration, loading from env if needed."""
    global _config
    if _config is None:
        _config = LLMConfig.from_env()
        issues = _config.validate()
        if issues:
            import logging
            logger = logging.getLogger("finlens.llm.config")
            for issue in issues:
                logger.warning("LLM config issue: %s", issue)
    return _config


def init_llm_config(config: LLMConfig) -> None:
    """Initialize the global LLM configuration."""
    global _config
    _config = config


def create_provider(config: Optional[LLMConfig] = None) -> LLMProvider:
    """Create an LLM provider based on configuration.

    Factory function that instantiates the appropriate provider class.
    This is the single point where provider selection happens, ensuring
    the rest of the codebase never hardcodes a provider.
    """
    if config is None:
        config = get_llm_config()

    if config.is_ollama:
        from app.ai.llm.ollama import OllamaProvider
        return OllamaProvider(
            model=config.model,
            base_url=config.ollama_base_url,
            timeout=config.timeout,
            max_retries=config.max_retries,
        )
    elif config.is_cloud:
        from app.ai.llm.cloud import CloudLLMProvider
        return CloudLLMProvider(
            model=config.model,
            base_url=config.cloud_base_url,
            api_key=config.cloud_api_key,
            timeout=config.timeout,
            max_retries=config.max_retries,
        )
    else:
        raise ValueError(f"Unknown LLM provider: {config.provider}")
