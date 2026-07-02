# services/tools/file_ops.py
import os
import logging
from crewai.tools import BaseTool
from core.exceptions import ToolException

logger = logging.getLogger("enterprise_ai.services.tools.file_ops")


class FileReadTool(BaseTool):
    name: str = "Read a file"
    description: str = (
        "Read the contents of a local file. "
        "Input must be a valid file path string."
    )

    def _run(self, file_path: str) -> str:
        try:
            if not os.path.exists(file_path):
                return f"File not found: {file_path}"
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            logger.info("File read: %s (%d chars)", file_path, len(content))
            return content
        except Exception as e:
            logger.error("File read failed: %s", e)
            raise ToolException("file_read", str(e))