"""Gunicorn production configuration for Render deployment."""
import os

# Port binding: Render automatically assigns an internal PORT (defaults to 5000 locally)
port = os.environ.get('PORT', '5000')
bind = f"0.0.0.0:{port}"

# Worker processes & threading:
# Render free/starter tiers have 512MB RAM. Using gthread with 2 workers and 4 threads
# delivers great concurrency for concurrent visitors while keeping memory overhead low.
workers = int(os.environ.get('WEB_CONCURRENCY', '2'))
threads = int(os.environ.get('PYTHON_GET_THREADS', '4'))
worker_class = 'gthread'

# Timeout: 120 seconds to allow for CSV exports and reporting
timeout = int(os.environ.get('GUNICORN_TIMEOUT', '120'))
keepalive = 5

# Logging: Stream all logs directly to stdout/stderr so Render captures them in the dashboard
accesslog = '-'
errorlog = '-'
loglevel = os.environ.get('LOG_LEVEL', 'info')
capture_output = True

# Process name
proc_name = 'kindora'
