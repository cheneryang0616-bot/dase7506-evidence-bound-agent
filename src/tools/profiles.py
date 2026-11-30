"""Data profile selection shared by tools, prompts and validation."""
from __future__ import annotations

import os


class ToolError(ValueError):
    """A request the selected evidence tools cannot answer."""


def using_v4() -> bool:
    return os.environ.get("EVIDENCE_DATA_PROFILE") == "v4"
