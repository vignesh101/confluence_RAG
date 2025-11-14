Confluence Tools API Server for Open WebUI

Overview
- A minimal FastAPI server exposing Confluence tools compatible with Open WebUI’s Tools API Server feature.
- Supports environment-based configuration for Confluence base URL, access token, optional email (for Basic Auth), proxy URL, and SSL verification toggle.
- Includes two tools:
  - `confluence_search`: Search Confluence with CQL and return top results.
  - `confluence_get_page`: Fetch page content by ID.

Quick Start
1. Create a virtual environment and install dependencies:
   - `python -m venv .venv && source .venv/bin/activate`
   - `pip install -r requirements.txt`
2. Set environment variables (see “Configuration” below). For convenience, copy `.env.example` to `.env` and edit values.
3. Run the server:
   - `uvicorn server.main:app --host 0.0.0.0 --port 8000`

Open WebUI Integration
- In Open WebUI, go to Settings → Tools → Add Tools API Server.
- Enter the base URL of this server (e.g., `http://localhost:8000`).
- This server exposes:
  - `GET /v1/tools` → returns available tool definitions.
  - `POST /v1/tools/call` → executes a tool by name.
  - `POST /v1/tools/{tool_name}` → executes a specific tool.

Configuration
- Environment variables:
  - `CONFLUENCE_BASE_URL` (required): Base URL to your Confluence (e.g., `https://your-domain.atlassian.net/wiki`).
  - `CONFLUENCE_ACCESS_TOKEN` (required): Confluence API token or PAT.
  - `CONFLUENCE_EMAIL` (optional): Email/username for Basic Auth with API token (Atlassian Cloud).
  - `PROXY_URL` (optional): Proxy URL for outbound requests (applies to http/https). Must include scheme, e.g. `http://username:password@hostname:port` or `http://hostname:port`.
  - `DISABLE_SSL_VERIFY` (optional, default: `true`): If `true`, disables TLS/SSL verification for outbound requests.

Auth Notes
- If `CONFLUENCE_EMAIL` is set, the server uses Basic Auth with `email:token`.
- If `CONFLUENCE_EMAIL` is not set, the server uses `Authorization: Bearer <token>`.

Endpoints
- `GET /v1/status` → Basic health with masked config.
- `GET /v1/tools` → JSON array of tool definitions (names, descriptions, argument schemas).
- `POST /v1/tools/call` → Body: `{ "tool_name": string, "arguments": object }`.
- `POST /v1/tools/confluence_search` → Body: tool arguments only.
- `POST /v1/tools/confluence_get_page` → Body: tool arguments only.

Examples
- Search:
  - `POST /v1/tools/call` with body:
    `{ "tool_name": "confluence_search", "arguments": { "query": "project plan", "limit": 100 } }` (supports pagination up to 500)
- Get page:
  - `POST /v1/tools/confluence_get_page` with body:
    `{ "page_id": "123456" }`

Development
- Format/lint as needed. No specific formatter enforced here.
- Network access is required for live Confluence calls.
