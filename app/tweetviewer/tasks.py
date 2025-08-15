from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from .models import UserTimeline
from .services import TwitterService


@shared_task
def update_all_timelines():
    """Update all timelines that are due for refresh"""
    service = TwitterService()

    # Get timelines that need updating (auto_update=True and last_fetched > 15 minutes ago)
    timelines = UserTimeline.objects.filter(
        auto_update=True,
        last_fetched__lte=timezone.now() - timedelta(minutes=15)
    )

    results = {
        'total': timelines.count(),
        'success': 0,
        'failed': 0,
        'new_tweets': 0
    }

    for timeline in timelines:
        try:
            new_tweets = service.fetch_user_timeline(timeline.twitter_user.username)
            results['success'] += 1
            results['new_tweets'] += new_tweets
        except Exception:
            results['failed'] += 1

    return results


@shared_task
def fetch_timeline(username):
    """Fetch a specific user's timeline"""
    service = TwitterService()
    try:
        new_tweets = service.fetch_user_timeline(username)
        return f"Successfully fetched {new_tweets} new tweets for @{username}"
    except Exception as e:
        return f"Failed to fetch tweets for @{username}: {str(e)}"
