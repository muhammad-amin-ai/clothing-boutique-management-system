"""Logging setup."""

import logging


def setup_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
    )
    # SQL statements are only logged when DB_ECHO is enabled explicitly.
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
