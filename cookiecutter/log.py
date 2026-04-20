"""Module for setting up logging."""

from __future__ import annotations

import json as json_module
import logging
import sys

LOG_LEVELS = {
    'DEBUG': logging.DEBUG,
    'INFO': logging.INFO,
    'WARNING': logging.WARNING,
    'ERROR': logging.ERROR,
    'CRITICAL': logging.CRITICAL,
}

LOG_FORMATS = {
    'DEBUG': '%(levelname)s %(name)s: %(message)s',
    'INFO': '%(levelname)s: %(message)s',
    'WARNING': '%(levelname)s: %(message)s',
    'ERROR': '%(levelname)s: %(message)s',
    'CRITICAL': '%(levelname)s: %(message)s',
}


class JsonFormatter(logging.Formatter):
    """Format log records as JSON strings for structured logging.

    Produces one JSON object per log record, suitable for ingestion by
    log aggregation systems such as ELK, Datadog, or CloudWatch.
    """

    def format(self, record: logging.LogRecord) -> str:
        """Format the log record as a JSON string.

        :param record: The log record to format.
        :return: JSON-formatted string containing log data.
        """
        log_entry = {
            'timestamp': self.formatTime(record, self.datefmt),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        if record.exc_info and record.exc_info[0] is not None:
            log_entry['exception'] = self.formatException(record.exc_info)
        if record.stack_info:
            log_entry['stack_info'] = self.formatStack(record.stack_info)
        return json_module.dumps(log_entry, default=str)


def _resolve_format(stream_level: str) -> str:
    """Resolve the appropriate log format string for the given level.

    Uses the format defined for the requested level when available. When no
    exact match exists, falls back to the most specific format defined at a
    lower severity, ultimately defaulting to the DEBUG format.

    :param stream_level: The logging level name (e.g., 'DEBUG', 'INFO').
    :return: A format string suitable for ``logging.Formatter``.
    """
    if stream_level in LOG_FORMATS:
        return LOG_FORMATS[stream_level]
    target_level = LOG_LEVELS[stream_level]
    best_format = None
    for fmt_name, fmt_string in LOG_FORMATS.items():
        if LOG_LEVELS[fmt_name] < target_level:
            best_format = fmt_string
    return best_format if best_format is not None else LOG_FORMATS['DEBUG']


def configure_logger(
    stream_level: str = 'DEBUG',
    debug_file: str | None = None,
    output_format: str = 'text',
) -> logging.Logger:
    """Configure logging for cookiecutter.

    Set up logging to stdout with given level. If ``debug_file`` is given set
    up logging to file with DEBUG level.

    :param stream_level: The level name for stdout stream logging.
    :param debug_file: Optional file path for DEBUG-level file logging.
    :param output_format: Log output format — ``'text'`` for human-readable
        plain-text output, or ``'json'`` for structured JSON output suitable
        for log aggregation pipelines.
    """
    # Set up 'cookiecutter' logger
    logger = logging.getLogger('cookiecutter')
    logger.setLevel(logging.DEBUG)

    # Remove all attached handlers, in case there was
    # a logger with using the name 'cookiecutter'
    del logger.handlers[:]

    # Create a file handler if a log file is provided
    if debug_file is not None:
        if output_format == 'json':
            debug_formatter = JsonFormatter()
        else:
            debug_formatter = logging.Formatter(LOG_FORMATS['DEBUG'])
        file_handler = logging.FileHandler(debug_file)
        file_handler.setLevel(LOG_LEVELS['DEBUG'])
        file_handler.setFormatter(debug_formatter)
        logger.addHandler(file_handler)

    # Get settings based on the given stream_level
    if output_format == 'json':
        log_formatter = JsonFormatter()
    else:
        log_formatter = logging.Formatter(_resolve_format(stream_level))
    log_level = LOG_LEVELS[stream_level]

    # Create a stream handler
    stream_handler = logging.StreamHandler(stream=sys.stdout)
    stream_handler.setLevel(log_level)
    stream_handler.setFormatter(log_formatter)
    logger.addHandler(stream_handler)

    return logger
