"""Background worker used by the dashboard and sales history sync buttons."""

from PySide6.QtCore import QObject, Signal, Slot

from app.database.connection import get_session
from app.services.sync_service import SyncService


class SyncWorker(QObject):
    finished = Signal(dict)
    failed = Signal(str)

    @Slot()
    def run(self) -> None:
        session = get_session()
        try:
            result = SyncService(session).sync()
            self.finished.emit(dict(result))
        except Exception as error:
            self.failed.emit(str(error))
        finally:
            session.close()

