"""
logging_config.py — Console-only logging.
Per spec: NO log files. Sensitive values must never be logged.
"""
import logging
import sys

_CONFIGURED = False

_SENSITIVE_HINTS = (
    "api_key", "apikey", "token", "password", "secret",
    "authorization", "bearer",
)


class _RedactingFilter(logging.Filter):
    """Best-effort scrub of obvious secrets in log messages."""
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
        except Exception:
            return True
        low = msg.lower()
        for hint in _SENSITIVE_HINTS:
            if hint in low and "=" in msg:
                # crude but effective: redact value after key=
                parts = []
                for token in msg.split():
                    if any(h in token.lower() for h in _SENSITIVE_HINTS) and "=" in token:
                        key = token.split("=", 1)[0]
                        parts.append(f"{key}=***")
                    else:
                        parts.append(token)
                record.msg = " ".join(parts)
                record.args = ()
                break
        return True


def setup_logging(level: int = logging.INFO) -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return
    root = logging.getLogger()
    root.setLevel(level)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))
    handler.addFilter(_RedactingFilter())
    root.addHandler(handler)

    # quiet noisy third-party loggers
    for noisy in ("httpx", "chromadb", "urllib3", "telegram.ext"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    _CONFIGURED = True
    logging.getLogger(__name__).info("Logging configured (console only).")


def get_logger(name: str) -> logging.Logger:
    setup_logging()
    return logging.getLogger(name)