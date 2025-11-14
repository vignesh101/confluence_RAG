from __future__ import annotations

import base64
from typing import Any, Dict, Optional

import httpx

from .config import Settings


class ConfluenceClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

        headers: dict[str, str] = {
            "Accept": "application/json",
        }

        # Auth: Basic (email + token) or Bearer (token only)
        if settings.confluence_email:
            userpass = f"{settings.confluence_email}:{settings.confluence_access_token}".encode(
                "utf-8"
            )
            b64 = base64.b64encode(userpass).decode("ascii")
            headers["Authorization"] = f"Basic {b64}"
        else:
            token = settings.confluence_access_token
            if token.lower().startswith("bearer "):
                headers["Authorization"] = token
            else:
                headers["Authorization"] = f"Bearer {token}"

        proxies: Optional[dict[str, str]] = None
        if settings.proxy_url:
            proxies = {"http": settings.proxy_url, "https": settings.proxy_url}

        self._client = httpx.Client(
            base_url=settings.confluence_base_url,
            headers=headers,
            proxies=proxies,
            timeout=30.0,
            verify=not settings.disable_ssl_verify,
        )

    def close(self) -> None:
        self._client.close()

    # Search using CQL
    def search(
        self,
        query: Optional[str] = None,
        space_key: Optional[str] = None,
        limit: int = 5,
        cql: Optional[str] = None,
    ) -> dict[str, Any]:
        # Build a default CQL if not provided
        if not cql:
            # Basic search by text, restricted to pages and optionally a space
            parts = ["type=page"]
            if query:
                # Surround with quotes to match phrase; Confluence CQL uses ~ for fuzzy text
                parts.append(f'text ~ "{query}"')
            if space_key:
                parts.append(f'space = "{space_key}"')
            cql = " and ".join(parts)

        params = {"cql": cql, "limit": str(limit)}
        # Confluence Cloud commonly uses /wiki/rest/api/...; we rely on provided base_url
        resp = self._client.get("/rest/api/search", params=params)
        resp.raise_for_status()
        data = resp.json()

        # Normalize results
        items: list[dict[str, Any]] = []
        for r in data.get("results", []):
            title = None
            url = None
            try:
                content = r.get("content") or {}
                title = content.get("title")
                links = r.get("_links") or {}
                base = links.get("base")
                webui = links.get("webui")
                if base and webui:
                    url = f"{base}{webui}"
            except Exception:
                pass
            items.append({
                "title": title,
                "url": url,
                "raw": r,
            })

        return {"results": items, "cql": cql}

    # Get page by ID with optional expand
    def get_page(self, page_id: str, expand: str = "body.storage") -> dict[str, Any]:
        params = {"expand": expand}
        resp = self._client.get(f"/rest/api/content/{page_id}", params=params)
        resp.raise_for_status()
        data = resp.json()

        # Try to extract storage HTML content if requested
        storage_html = None
        try:
            storage_html = (
                data.get("body", {})
                .get("storage", {})
                .get("value")
            )
        except Exception:
            storage_html = None

        link = None
        try:
            base = data.get("_links", {}).get("base")
            webui = data.get("_links", {}).get("webui")
            if base and webui:
                link = f"{base}{webui}"
        except Exception:
            link = None

        return {
            "id": data.get("id"),
            "title": data.get("title"),
            "link": link,
            "storage_html": storage_html,
            "raw": data,
        }

