"""Central logging configuration.

Called once at app startup. Gives every `logging.getLogger(__name__)` in the app
a consistent, readable format and INFO level, and quiets noisy third-party loggers.

Also provides session_id log correlation: `agent/graph.py` sets `session_id_ctx`
for the duration of one agent run, and every log line emitted during that run —
across all nodes, tools, and generation.py — is tagged with it automatically via
a logging filter, with no need to thread session_id through each function signature.
"""
import logging
from contextvars import ContextVar

session_id_ctx: ContextVar[str] = ContextVar("session_id", default="-")


class _SessionIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.session_id = session_id_ctx.get()
        return True


def configure_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | session=%(session_id)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,  # override any handler uvicorn/gunicorn installed first
    )
    # filters must live on the handler (not the logger) to apply to every
    # propagated record regardless of which module's logger emitted it
    session_filter = _SessionIdFilter()
    for handler in logging.getLogger().handlers:
        handler.addFilter(session_filter)
    # third-party libraries are chatty at INFO — keep them at WARNING
    for noisy in ("httpx", "httpcore", "botocore", "boto3", "urllib3",
                  "sentence_transformers", "watchfiles", "openai", "groq"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
