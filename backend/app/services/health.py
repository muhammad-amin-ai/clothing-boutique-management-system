import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.exceptions import ServiceUnavailableError

logger = logging.getLogger(__name__)


def check_database(db: Session) -> None:
    """Raise ServiceUnavailableError if the database cannot answer a trivial query."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        # Details (host, driver message) stay in the log, not in the response.
        logger.exception("Database health check failed")
        raise ServiceUnavailableError("The database is not reachable.") from None
