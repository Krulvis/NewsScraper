import traceback

from asgiref import sync
from django.core.management.base import BaseCommand

from ...services import TwitterService, create_user_profile_async, create_tweet_async


class Command(BaseCommand):
    help = 'Fetch a Twitter user and their tweets'

    def add_arguments(self, parser):
        parser.add_argument('--tweets', type=int, default=200, help='Number of tweets to fetch')

    def handle(self, *args, **options):
        sync.async_to_sync(self.fetch_tweets)()

    async def fetch_tweets(self):
        try:
            self.stdout.write(f"Fetching Twitter tweets...")
            service = TwitterService()
            await service.login()
            user = await service.user()
            twitter_user = await create_user_profile_async(user)
            following = await user.get_following()
            for follow in following:
                follow_user = await create_user_profile_async(follow)
                tweets = await follow.get_tweets('Tweets')
                for tweet_data in tweets:
                    tweet, created = await create_tweet_async(follow_user, tweet_data)
                    if created:
                        self.stdout.write(
                            self.style.SUCCESS(f"Successfully stored tweet {tweet.tweet_id} by {follow_user.username}")
                        )
        except Exception as e:
            traceback.print_exc()
            self.stdout.write(self.style.ERROR(f"Error: {str(e)}"))
