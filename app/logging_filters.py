import logging
import re
from typing import Iterable


SECRET_PATTERNS: Iterable[re.Pattern[str]] = (
    re.compile(r"sk-[A-Za-z0-9_\-]+"),
    re.compile(r"sk-proj-[A-Za-z0-9_\-]+"),
    re.compile(r"Bearer\s+[A-Za-z0-9._\-]+", re.IGNORECASE),
    re.compile(r'("client_secret"\s*:\s*")([^"]+)(")', re.IGNORECASE),
    re.compile(r'("value"\s*:\s*")([A-Za-z0-9._\-]+)(")'),
    re.compile(r'("transcript"\s*:\s*")([^"\\]*(?:\\.[^"\\]*)*)(")', re.IGNORECASE),
    re.compile(r'("text"\s*:\s*")([^"\\]*(?:\\.[^"\\]*)*)(")', re.IGNORECASE),
)


class SensitiveDataFilter(logging.Filter):
    """Redacts obvious secrets and transcript-like content from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        for pattern in SECRET_PATTERNS:
            if pattern.groups >= 3:
                msg = pattern.sub(r"\1[REDACTED]\3", msg)
            else:
                msg = pattern.sub("[REDACTED]", msg)
        record.msg = msg
        record.args = ()
        return True


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s %(message)s",
    )
    sensitive_filter = SensitiveDataFilter()
    for logger_name in ("app",):
        logging.getLogger(logger_name).addFilter(sensitive_filter)
