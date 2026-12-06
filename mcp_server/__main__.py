"""Entry point: `python -m mcp_server` (from the repository root) serves over stdio."""
import os
from pathlib import Path

from mcp_server.server import build_server

if __name__ == "__main__":
    build_server(Path(os.environ.get("HAVEN_PLAN_ROOT", os.getcwd()))).run("stdio")
