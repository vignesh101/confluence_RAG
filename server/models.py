from __future__ import annotations

from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters: Dict[str, Any]


class ToolCallRequest(BaseModel):
    tool_name: str = Field(..., description="Name of the tool to execute")
    arguments: Dict[str, Any] = Field(default_factory=dict)


class ToolCallResponse(BaseModel):
    ok: bool
    tool_name: str
    content: str | None = None
    data: Dict[str, Any] | None = None
    error: str | None = None


class ConfluenceSearchArgs(BaseModel):
    query: Optional[str] = Field(None, description="Query string to search for")
    space_key: Optional[str] = Field(
        None, description="Restrict search to a Confluence space key"
    )
    limit: int = Field(5, ge=1, le=500, description="Maximum number of results (paginated)")
    cql: Optional[str] = Field(None, description="Raw CQL to use (overrides other args)")


class ConfluenceGetPageArgs(BaseModel):
    page_id: str = Field(..., description="Confluence page ID")
    expand: str = Field(
        "body.storage",
        description="Comma-separated expand fields (e.g., body.storage,version,space)",
    )
