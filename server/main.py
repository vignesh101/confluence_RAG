from __future__ import annotations

import os
from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from dotenv import load_dotenv

from .config import Settings
from .confluence_client import ConfluenceClient
from .models import (
    ConfluenceGetPageArgs,
    ConfluenceSearchArgs,
    ToolCallRequest,
    ToolCallResponse,
    ToolDefinition,
)


# Load .env if present
load_dotenv()

app = FastAPI(title="Confluence Tools API Server", version="0.1.0")


def get_settings() -> Settings:
    return Settings.from_env()


def get_tools_definitions() -> list[ToolDefinition]:
    # Match Open WebUI tools style: name, description, parameters as JSON Schema
    return [
        ToolDefinition(
            name="confluence_search",
            description="Search Confluence content using CQL and return results.",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query (text)"},
                    "space_key": {
                        "type": "string",
                        "description": "Restrict to a Confluence space key",
                    },
                    "limit": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 500,
                        "default": 5,
                        "description": "Max number of results (paginated)",
                    },
                    "cql": {
                        "type": "string",
                        "description": "Raw CQL (overrides other args)",
                    },
                },
                "required": [],
            },
        ),
        ToolDefinition(
            name="confluence_get_page",
            description="Fetch a Confluence page by ID and return details.",
            parameters={
                "type": "object",
                "properties": {
                    "page_id": {
                        "type": "string",
                        "description": "Confluence page ID",
                    },
                    "expand": {
                        "type": "string",
                        "default": "body.storage",
                        "description": "Fields to expand (e.g., body.storage)",
                    },
                },
                "required": ["page_id"],
            },
        ),
    ]


@app.get("/v1/status")
def status() -> dict[str, Any]:
    """Health and masked config for debugging."""
    try:
        s = get_settings()
        masked_token = (
            (s.confluence_access_token[:4] + "***" + s.confluence_access_token[-2:])
            if s.confluence_access_token and len(s.confluence_access_token) > 6
            else "***"
        )
        return {
            "ok": True,
            "confluence_base_url": s.confluence_base_url,
            "proxy_url": s.proxy_url,
            "disable_ssl_verify": s.disable_ssl_verify,
            "auth_mode": "basic" if s.confluence_email else "bearer",
            "token": masked_token,
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.get("/v1/tools")
def list_tools() -> dict[str, Any]:
    return {"tools": [t.model_dump() for t in get_tools_definitions()]}


def _get_client() -> ConfluenceClient:
    settings = get_settings()
    return ConfluenceClient(settings)


def _tool_confluence_search(args: dict[str, Any]) -> ToolCallResponse:
    try:
        parsed = ConfluenceSearchArgs(**args)
    except ValidationError as ve:
        return ToolCallResponse(ok=False, tool_name="confluence_search", error=str(ve))

    client = _get_client()
    try:
        result = client.search(
            query=parsed.query,
            space_key=parsed.space_key,
            limit=parsed.limit,
            cql=parsed.cql,
        )
        # Compose a concise content string for LLM consumption
        lines = []
        for i, item in enumerate(result.get("results", []), start=1):
            title = item.get("title") or "(no title)"
            url = item.get("url") or "(no url)"
            lines.append(f"{i}. {title} — {url}")
        content = "\n".join(lines) if lines else "No results."
        return ToolCallResponse(
            ok=True, tool_name="confluence_search", content=content, data=result
        )
    except Exception as e:
        return ToolCallResponse(ok=False, tool_name="confluence_search", error=str(e))
    finally:
        client.close()


def _tool_confluence_get_page(args: dict[str, Any]) -> ToolCallResponse:
    try:
        parsed = ConfluenceGetPageArgs(**args)
    except ValidationError as ve:
        return ToolCallResponse(ok=False, tool_name="confluence_get_page", error=str(ve))

    client = _get_client()
    try:
        data = client.get_page(page_id=parsed.page_id, expand=parsed.expand)
        # Create content with title and link for LLM
        title = data.get("title") or parsed.page_id
        link = data.get("link") or ""
        content = f"{title}\n{link}".strip()
        return ToolCallResponse(
            ok=True, tool_name="confluence_get_page", content=content, data=data
        )
    except Exception as e:
        return ToolCallResponse(ok=False, tool_name="confluence_get_page", error=str(e))
    finally:
        client.close()


@app.post("/v1/tools/call", response_model=ToolCallResponse)
def call_tool(req: ToolCallRequest) -> ToolCallResponse:
    name = req.tool_name
    args = req.arguments or {}
    if name == "confluence_search":
        return _tool_confluence_search(args)
    elif name == "confluence_get_page":
        return _tool_confluence_get_page(args)
    else:
        raise HTTPException(status_code=404, detail=f"Unknown tool: {name}")


@app.post("/v1/tools/confluence_search", response_model=ToolCallResponse)
def call_confluence_search(args: dict[str, Any]) -> ToolCallResponse:
    return _tool_confluence_search(args)


@app.post("/v1/tools/confluence_get_page", response_model=ToolCallResponse)
def call_confluence_get_page(args: dict[str, Any]) -> ToolCallResponse:
    return _tool_confluence_get_page(args)


# Basic root and health endpoints
@app.get("/")
def root() -> dict[str, Any]:
    return {"message": "Confluence Tools API Server", "version": "0.1.0"}

@app.get("/healthz")
def healthz() -> dict[str, Any]:
    return {"ok": True}
