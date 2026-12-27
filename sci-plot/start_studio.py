# -*- coding: utf-8 -*-
"""
sci-plot Studio launcher (one-click interactive figure & layout workbench).

Usage:
  python start_studio.py            # start server & open browser automatically
  python start_studio.py --port 9000
"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent
APP_DIR = SKILL_DIR / "app"
SCRIPTS_DIR = SKILL_DIR / "scripts"

for p in (str(APP_DIR), str(SCRIPTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="sci-plot Studio interactive workbench")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()

    import server  # noqa: E402
    server.main(port=args.port, open_browser=not args.no_browser)
