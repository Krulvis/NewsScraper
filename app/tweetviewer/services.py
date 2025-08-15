import logging
from datetime import datetime

from asgiref.sync import sync_to_async
from django.conf import settings
from django.utils import timezone
from twikit import Client, User

from .models import TwitterUser, Tweet, UserTimeline, FetchLog

logger = logging.getLogger(__name__)


def find_user_profile(user_id: str) -> TwitterUser | None:
    """Find a user profile in the database"""
    try:
        return TwitterUser.objects.get(twitter_id=user_id)
    except TwitterUser.DoesNotExist:
        return None


def create_user_profile(user: User) -> TwitterUser:
    # Save or update user in database
    twitter_user, created = TwitterUser.objects.update_or_create(
        twitter_id=user.id,
        defaults={
            'username': user.name,
            'display_name': user.screen_name,
            'profile_image_url': user.profile_image_url,
            'bio': user.description,
            'followers_count': user.followers_count,
            'following_count': user.following_count,
            'verified': user.verified,
        }
    )
    return twitter_user


async def create_user_profile_async(user: User) -> TwitterUser:
    return await sync_to_async(create_user_profile)(user)


def update_timeline(twitter_user: TwitterUser):
    timeline, _ = UserTimeline.objects.update_or_create(
        user_id=1,  # System user or admin
        twitter_user=twitter_user,
        defaults={'last_fetched': timezone.now()}
    )
    return timeline


async def update_timeline_async(twitter_user: TwitterUser) -> UserTimeline:
    return await sync_to_async(update_timeline)(twitter_user)


def create_tweet(twitter_user: TwitterUser, tweet_data):
    tweet, created = Tweet.objects.get_or_create(
        tweet_id=tweet_data.id,
        defaults={
            'user': twitter_user,
            'content': tweet_data.full_text,
            'created_at': datetime.strptime(tweet_data.created_at, '%a %b %d %H:%M:%S %z %Y'),
            'retweet_count': tweet_data.retweet_count,
            'favorite_count': tweet_data.favorite_count,
            'reply_count': tweet_data.reply_count,
            'in_reply_to': tweet_data.in_reply_to,
            # Store media URLs if available
            'media_urls': [media.media_url for media in
                           tweet_data.media],
            'raw_data': tweet_data._data,
        }
    )
    return tweet, created


async def create_tweet_async(twitter_user: TwitterUser, tweet_data):
    return await sync_to_async(create_tweet)(twitter_user, tweet_data)


class TwitterService:
    """Service for handling Twitter API interactions via twikit"""

    def __init__(self):
        # Initialize with credentials from settings
        self.client = Client(
            language='en-NL',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
        )

    async def login(self):
        try:
            await self.client.login(
                auth_info_1=settings.TWIKIT_USERNAME,
                auth_info_2=settings.TWIKIT_EMAIL,
                password=settings.TWIKIT_PASSWORD,
                cookies_file='cookies.json'
            )
        except Exception as e:
            logger.error(f"Failed to login to Twikit: {str(e)}")
            raise

    async def user(self) -> User:
        return await self.client.user()

    async def fetch_user_profile(self, user_id: str):
        """Fetch a user's profile information"""
        try:
            # Get user profile from Twitter
            user_data = await self.client.get_user_by_id(user_id)

            return user_data
        except Exception as e:
            logger.error(f"Error fetching user profile for id={user_id}: {str(e)}")
            raise

    async def fetch_user_tweets(self, user_id: str, count=200, since_id=None):
        """Fetch tweets from a user's timeline"""
        new_tweets_count = 0
        try:
            # Ensure user exists in our database
            twitter_user = await sync_to_async(find_user_profile)(user_id)
            if not twitter_user:
                twitter_user = await self.fetch_user_profile(user_id)

            # Fetch timeline
            timeline_params = {'count': count, 'exclude_replies': True}
            if since_id:
                timeline_params['since_id'] = since_id

            tweets = await self.client.get_user_tweets(user_id, 'Tweets')

            # Process fetched tweets
            for tweet_data in tweets:
                # Check if we already have this tweet
                tweet, created = await sync_to_async(create_tweet)(twitter_user, tweet_data)

                if created:
                    new_tweets_count += 1

            # Update the UserTimeline record or create it for the system user
            timeline = await sync_to_async(update_timeline)(twitter_user)

            # Log the fetch operation
            # FetchLog.objects.create(
            #     timeline=timeline,
            #     status='success',
            #     tweets_fetched=new_tweets_count
            # )
        except Exception as e:
            logger.error(f"Error fetching timeline for id={user_id}: {str(e)}")

            # Log the error
            twitter_user = TwitterUser.objects.get(twitter_id=user_id)
            timeline = UserTimeline.objects.filter(twitter_user=twitter_user).first()

            FetchLog.objects.create(
                timeline=timeline,
                status='failure',
                error_message=str(e)
            )
        return new_tweets_count
