import logging
import sys

from apps.api.app.common.request_context import get_request_id


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = get_request_id() or "-"
        return True


def configure_logging(service: str = "api", level: str = "INFO") -> None:
    root = logging.getLogger()
    if root.handlers:
        return

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            fmt=(
                "%(asctime)s level=%(levelname)s service=%(service)s "
                "request_id=%(request_id)s message=%(message)s"
            )
        )
    )
    handler.addFilter(RequestIdFilter())

    class ServiceFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            record.service = service
            return True

    handler.addFilter(ServiceFilter())
    root.addHandler(handler)
    root.setLevel(level)
