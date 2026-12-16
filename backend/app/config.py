"""Local portfolio API configuration."""
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "data-science"))


def env_path(key, default):
    return Path(os.getenv(key, default)).expanduser().resolve()


@dataclass
class Settings:
    history: Path = field(default_factory=lambda: env_path("RESOLVEIQ_HISTORY_DB", ROOT / "database/resolveiq.db"))
    demo: Path = field(default_factory=lambda: env_path("RESOLVEIQ_DEMO_DB", ROOT / "backend/runtime/demo.db"))
    analytics: Path = ROOT / "business-intelligence"
    reports: Path = ROOT / "data-science/model_reports"
    origins: tuple = field(default_factory=lambda: tuple(s.strip() for s in os.getenv(
        "RESOLVEIQ_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if s.strip()))

    def __post_init__(self):
        if self.demo.resolve() == self.history.resolve() or (
            self.demo.exists() and self.history.exists() and self.demo.samefile(self.history)
        ):
            raise ValueError("Demo and historical databases require distinct paths")
        from urllib.parse import urlsplit
        for origin in self.origins:
            url = urlsplit(origin)
            if url.scheme not in ("http","https") or url.hostname not in ("localhost","127.0.0.1","::1") or url.path or url.username or url.query or url.fragment:
                raise ValueError("CORS origins must be localhost origins")
