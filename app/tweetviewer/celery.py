import os

from celery import Celery

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tweetviewer.settings')

app = Celery('tweetviewer')

# Load task modules from all registered Django app configs.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks in all installed apps
app.autodiscover_tasks()

# Configure periodic tasks
app.conf.beat_schedule = {
    'update-timelines-every-15-minutes': {
        'task': 'tweetapp.tasks.update_all_timelines',
        'schedule': 900.0,  # 15 minutes
    },
}
