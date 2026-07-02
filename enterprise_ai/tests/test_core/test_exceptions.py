# tests/test_core/test_exceptions.py
import pytest
from core.exceptions import (
    EnterpriseAIError,
    AgentExecutionError,
    RAGError,
    RateLimitError,
    ConfigurationError,
    ToolException,
)


class TestExceptionHierarchy:
    """Test that all custom exceptions inherit from the base EnterpriseAIError."""

    def test_enterprise_ai_error_is_exception(self):
        """Base class inherits from standard Exception."""
        err = EnterpriseAIError("base error")
        assert isinstance(err, Exception)

    def test_agent_execution_error_inherits(self):
        err = AgentExecutionError("agent failed")
        assert isinstance(err, EnterpriseAIError)
        assert str(err) == "agent failed"

    def test_rag_error_inherits(self):
        err = RAGError("rag lookup failed")
        assert isinstance(err, EnterpriseAIError)

    def test_rate_limit_error_inherits(self):
        err = RateLimitError("groq rate limited")
        assert isinstance(err, EnterpriseAIError)

    def test_configuration_error_inherits(self):
        err = ConfigurationError("missing GROQ_API_KEY")
        assert isinstance(err, EnterpriseAIError)


class TestToolException:
    """Test ToolException message formatting."""

    def test_tool_exception_message_format(self):
        """Message must include the tool name in the [Tool:name] prefix."""
        err = ToolException(tool_name="SearchTool", message="connection timeout")
        assert "[Tool:SearchTool]" in str(err)
        assert "connection timeout" in str(err)

    def test_tool_exception_stores_tool_name(self):
        """Tool name should be accessible as an attribute."""
        err = ToolException(tool_name="RAGRetriever", message="no documents found")
        assert err.tool_name == "RAGRetriever"

    def test_tool_exception_inherits_from_base(self):
        err = ToolException("AnyTool", "some error")
        assert isinstance(err, EnterpriseAIError)
        assert isinstance(err, Exception)

    def test_can_be_raised_and_caught_as_base(self):
        """ToolException must be catchable as EnterpriseAIError."""
        with pytest.raises(EnterpriseAIError):
            raise ToolException("WebSearch", "quota exceeded")
