"""Gunicorn configuration. Override the numbers through the environment."""

import os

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

accesslog = "-"
errorlog = "-"
