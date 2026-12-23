from PyQt5.QtCore import QThread, pyqtSignal

from ..core.arxiv_client import ArxivError


class SearchWorker(QThread):
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str, str)

    def __init__(self, service_factory, query, force_refresh=False, parent=None):
        super().__init__(parent)
        self._search = lambda: service_factory().search(query, force_refresh=force_refresh)

    def run(self) -> None:
        try:
            outcome = self._search()
        except ArxivError as error:
            self.failed.emit(error.message, error.details)
        except Exception as error:  # noqa: BLE001 - передаём сбой из потока в интерфейс
            self.failed.emit(
                "При выполнении поиска произошла непредвиденная ошибка.", f"{type(error).__name__}: {error}"
            )
        else:
            self.succeeded.emit(outcome)
