"""Run Discount Finder quietly, for a server or a scheduled task: serve.py <address> <port>

Log: discount_finder.log in LOG_DIR (from .env or the environment), or next to this file.
Which shops people look up is never written down.
"""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parent


def log_handler():
    for folder in (os.environ.get("LOG_DIR"), ROOT):
        if not folder:
            continue
        try:
            Path(folder).mkdir(parents=True, exist_ok=True)
            return RotatingFileHandler(Path(folder) / "discount_finder.log", maxBytes=1_000_000,
                                       backupCount=3, encoding="utf-8")
        except OSError:
            continue  # the log drive is missing: use the app's own folder
    return logging.NullHandler()


def main():
    host = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8642
    from app.main import app  # also reads .env

    logging.basicConfig(level=logging.INFO, handlers=[log_handler()],
                        format="%(asctime)s %(levelname)s %(message)s")
    for name in ("httpx", "httpcore"):  # their info lines hold the shop's address
        logging.getLogger(name).setLevel(logging.WARNING)
    uvicorn.run(app, host=host, port=port, log_config=None, access_log=False)


if __name__ == "__main__":
    main()
