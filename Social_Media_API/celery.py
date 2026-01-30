import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Social_Media_API.settings")

app = Celery("Social_Media_API")

app.conf.task_always_eager = False
app.conf.task_trace_configs = True

app.config_from_object("django.conf:settings", namespace="CELERY")

app.autodiscover_tasks()
