# core/enums.py — status enums
from enum import Enum


class WorkflowStatus(str, Enum):
    """Status values for each stage in the research pipeline."""
    START = "start"
    RESEARCHING = "researching"
    DRAFTED = "drafted"
    REVIEWING = "reviewing"
    REVIEWED = "reviewed"
    POLISHING = "polishing"
    CITED = "cited"
    TRANSLATED = "translated"
    COMPLETE = "complete"
    EVALUATED = "evaluated"
    FAILED = "failed"
