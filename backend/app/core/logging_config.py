"""Central logging configuration.

Called once at app startup. Gives every `logging.getLogger(__name__)` in the app
a consistent, readable format and INFO level, and quiets noisy third-party loggers.
"""
import logging


def configure_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,  # override any handler uvicorn/gunicorn installed first
    )
    # third-party libraries are chatty at INFO — keep them at WARNING
    for noisy in ("httpx", "httpcore", "botocore", "boto3", "urllib3",
                  "sentence_transformers", "watchfiles", "openai", "groq"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
