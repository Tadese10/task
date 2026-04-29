from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    clickhouse_host: str = os.getenv("CLICKHOUSE_HOST", "localhost")
    clickhouse_port: int = int(os.getenv("CLICKHOUSE_PORT", "8123"))
    clickhouse_user: str = os.getenv("CLICKHOUSE_USER", "infobelpro")
    clickhouse_password: str = os.getenv("CLICKHOUSE_PASSWORD", "infobelpro")
    clickhouse_database: str = os.getenv("CLICKHOUSE_DATABASE", "infobelpro")
    firms_path: Path = Path(os.getenv("FIRMS_PATH", REPO_ROOT / "data" / "infobelpro_firms_mons.parquet"))
    overture_dir: Path = Path(os.getenv("OVERTURE_DIR", REPO_ROOT / "data" / "overture"))


SETTINGS = Settings()
