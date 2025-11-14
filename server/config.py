import os
from dataclasses import dataclass


def _bool_env(name: str, default: bool = False) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return str(val).strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass
class Settings:
    confluence_base_url: str
    confluence_access_token: str
    confluence_email: str | None
    proxy_url: str | None
    disable_ssl_verify: bool

    @classmethod
    def from_env(cls) -> "Settings":
        base_url = os.getenv("CONFLUENCE_BASE_URL", "").rstrip("/")
        token = os.getenv("CONFLUENCE_ACCESS_TOKEN", "")
        email = os.getenv("CONFLUENCE_EMAIL")
        proxy = os.getenv("PROXY_URL")
        disable_ssl = _bool_env("DISABLE_SSL_VERIFY", True)

        if not base_url:
            raise RuntimeError("CONFLUENCE_BASE_URL is required")
        if not token:
            raise RuntimeError("CONFLUENCE_ACCESS_TOKEN is required")

        return cls(
            confluence_base_url=base_url,
            confluence_access_token=token,
            confluence_email=email,
            proxy_url=proxy,
            disable_ssl_verify=disable_ssl,
        )


