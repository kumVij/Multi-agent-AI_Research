# core/exceptions.py
class EnterpriseAIError(Exception):
    """Base exception for the enterprise_ai application."""

class AgentExecutionError(EnterpriseAIError):
    """Raised when an agent fails to execute its task."""

class RAGError(EnterpriseAIError):
    """Raised when a RAG pipeline operation fails."""

class RateLimitError(EnterpriseAIError):
    """Raised when an external API rate-limits the request."""

class ConfigurationError(EnterpriseAIError):
    """Raised when a required configuration value is missing or invalid."""

class ToolException(EnterpriseAIError):
    """Raised when a tool fails to execute."""
    def __init__(self, tool_name: str, message: str):
        self.tool_name = tool_name
        super().__init__(f"[Tool:{tool_name}] {message}")