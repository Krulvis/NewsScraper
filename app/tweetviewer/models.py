from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class TwitterUser(models.Model):
    """Model to store Twitter user information"""
    twitter_id = models.CharField(max_length=100, unique=True)
    username = models.CharField(max_length=50)
    display_name = models.CharField(max_length=100)
    profile_image_url = models.URLField(max_length=500)
    bio = models.TextField(blank=True, null=True)
    followers_count = models.PositiveIntegerField(default=0)
    following_count = models.PositiveIntegerField(default=0)
    verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"@{self.username}"

    class Meta:
        indexes = [
            models.Index(fields=['username']),
        ]


class Tweet(models.Model):
    """Model to store tweet information"""
    tweet_id = models.CharField(max_length=100, unique=True)
    user = models.ForeignKey(TwitterUser, on_delete=models.CASCADE, related_name='tweets')
    content = models.TextField()
    created_at = models.DateTimeField()
    retweet_count = models.PositiveIntegerField(default=0)
    favorite_count = models.PositiveIntegerField(default=0)
    reply_count = models.PositiveIntegerField(default=0)
    in_reply_to = models.CharField(max_length=50, null=True)
    original_tweet = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL,
                                       related_name='retweets')
    media_urls = models.JSONField(default=list, blank=True)

    # Store the raw JSON for future fields we might want to extract
    raw_data = models.JSONField(null=True, blank=True)

    # Local user interactions
    bookmarked_by = models.ManyToManyField(User, blank=True, related_name='bookmarked_tweets')

    def __str__(self):
        return f"{self.content[:50]}..."

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['tweet_id']),
        ]


class UserTimeline(models.Model):
    """Model to track user timelines"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='timelines')
    twitter_user = models.ForeignKey(TwitterUser, on_delete=models.CASCADE, related_name='followers')
    last_fetched = models.DateTimeField(default=timezone.now)
    auto_update = models.BooleanField(default=True)

    class Meta:
        unique_together = ('user', 'twitter_user')


class FetchLog(models.Model):
    """Model to log Twitter API fetch operations"""
    STATUS_CHOICES = (
        ('success', 'Success'),
        ('failure', 'Failure'),
        ('partial', 'Partial Success')
    )

    timeline = models.ForeignKey(UserTimeline, null=True, blank=True, on_delete=models.CASCADE)
    timestamp = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    tweets_fetched = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.timeline} - {self.timestamp} - {self.status}"
