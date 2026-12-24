"""Gunicorn configuration. Override the numbers through the environment."""

import os
import tempfile

bind = "0.0.0.0:8000"
worker_class = "gthread"
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))
threads = int(os.environ.get("WEB_THREADS", "4"))
timeout = int(os.environ.get("WEB_TIMEOUT", "30"))
graceful_timeout = 30
# Longer than the idle timeout of the proxy in front, so that the proxy is the
# side that closes idle connections.
keepalive = 75

# Recycle workers now and then to contain slow memory growth.
max_requests = 1000
max_requests_jitter = 100

# Heartbeats on a disk-backed directory can block a worker.
worker_tmp_dir = "/dev/shm"

# The management socket is not used and would need a writable home directory.
control_socket_disable = True

# The application logs requests itself, with their id and duration.
accesslog = None
logconfig_dict = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"json": {"()": "core.observability.JsonFormatter"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "json"}},
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "gunicorn.error": {"level": "INFO", "handlers": [], "propagate": True},
        # Turned off here too: a logging configuration overrides "accesslog".
        "gunicorn.access": {"level": "CRITICAL", "handlers": [], "propagate": False},
    },
}

if os.environ.get("METRICS_ENABLED", "").lower() in {"1", "on", "true", "yes"}:
    # Each process writes its numbers here so that any of them can report the total.
    os.environ.setdefault("PROMETHEUS_MULTIPROC_DIR", tempfile.mkdtemp())

    def child_exit(server, worker):
        from prometheus_client import multiprocess

        multiprocess.mark_process_dead(worker.pid)
