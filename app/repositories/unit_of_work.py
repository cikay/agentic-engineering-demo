from sqlalchemy.orm import Session


class UnitOfWork:
    """Saves the changes of all repositories that use the same session, or none of them."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def commit(self) -> None:
        """Make the changes permanent. This also releases the database locks."""
        self._session.commit()
