import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = ROOT_DIR / ".env"

if ENV_PATH.exists():
    load_dotenv(ENV_PATH)
else:
    load_dotenv(ROOT_DIR / ".env.example")


class Settings:
    def __init__(self) -> None:
        self.bind_host: str = os.getenv("BIND_HOST", "127.0.0.1")
        self.bind_port: int = int(os.getenv("BIND_PORT", "8765"))
        raw_token = os.getenv("SESSION_TOKEN", "").strip()
        self.session_token: str = raw_token if raw_token else secrets.token_hex(16)
        self.allowed_extension_id: str = os.getenv("ALLOWED_EXTENSION_ID", "").strip()
        self.answer_provider: str = os.getenv("ANSWER_PROVIDER", "local").strip() or "local"
        self.enable_api_mode: bool = os.getenv("ENABLE_API_MODE", "false").lower() == "true"
        self.enable_name_filter: bool = os.getenv("ENABLE_NAME_FILTER", "false").lower() == "true"
        self.MAX_UPLOAD_BYTES: int = int(float(os.getenv("MAX_UPLOAD_MB", "25")) * 1024 * 1024)

    def is_origin_allowed(self, origin: str | None) -> bool:
        if not origin:
            # Allow local CLI / curl / pytest requests with no Origin header
            return True
        if origin == "https://meet.google.com":
            # Allow the Google Meet content script overlay to call local endpoints (protected by X-Session-Token)
            return True
        if not origin.startswith("chrome-extension://"):
            return False
        if self.allowed_extension_id:
            return origin == f"chrome-extension://{self.allowed_extension_id}"
        # During local unpacked dev before ALLOWED_EXTENSION_ID is pinned, allow chrome-extension://<32-char-id>
        ext_id = origin.removeprefix("chrome-extension://").strip("/")
        return len(ext_id) == 32 and ext_id.isalnum()


settings = Settings()
