# app/tweetapp/views.py
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_POST

from .models import Tweet, TwitterUser, UserTimeline
from .services import TwitterService
from .tasks import fetch_timeline


def home(request):
    """Home view showing the latest tweets"""
    tweets = Tweet.objects.select_related('user').order_by('-created_at')[:50]
    return render(request, 'home.html', {'tweets': tweets})


def user_timeline(request, username):
    """View for a specific user's timeline"""
    twitter_user = get_object_or_404(TwitterUser, username__iexact=username)
    tweets = twitter_user.tweets.order_by('-created_at')

    # Pagination
    paginator = Paginator(tweets, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'user_timeline.html', {
        'twitter_user': twitter_user,
        'page_obj': page_obj
    })


@login_required
@require_POST
def follow_user(request):
    """API endpoint to follow a Twitter user"""
    username = request.POST.get('username')

    if not username:
        return JsonResponse({'success': False, 'error': 'Username is required'})

    try:
        # Initialize the service
        service = TwitterService()

        # Fetch the user first
        twitter_user = service.fetch_user_profile(username)

        # Create or update the timeline
        timeline, created = UserTimeline.objects.update_or_create(
            user=request.user,
            twitter_user=twitter_user,
            defaults={'auto_update': True}
        )

        # Trigger background task to fetch tweets
        fetch_timeline.delay(username)

        return JsonResponse({
            'success': True,
            'message': f'Now following @{username}',
            'created': created
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
def my_timeline(request):
    """View showing tweets from all users the current user is following"""
    # Get all Twitter users the current user is following
    following = UserTimeline.objects.filter(user=request.user).values_list('twitter_user', flat=True)

    # Get tweets from those users
    tweets = Tweet.objects.filter(user__in=following).order_by('-created_at')

    # Pagination
    paginator = Paginator(tweets, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'my_timeline.html', {'page_obj': page_obj})


def search(request):
    """Search for tweets or users"""
    query = request.GET.get('q', '')

    if not query:
        return render(request, 'search.html', {'query': query})

    # Search for tweets
    tweets = Tweet.objects.filter(content__icontains=query).order_by('-created_at')

    # Search for users
    users = TwitterUser.objects.filter(
        Q(username__icontains=query) |
        Q(display_name__icontains=query)
    )

    return render(request, 'search.html', {
        'query': query,
        'tweets': tweets[:20],
        'users': users[:10]
    })


@login_required
@require_POST
def bookmark_tweet(request, tweet_id):
    """API endpoint to bookmark a tweet"""
    tweet = get_object_or_404(Tweet, tweet_id=tweet_id)

    if request.user in tweet.bookmarked_by.all():
        # Remove bookmark
        tweet.bookmarked_by.remove(request.user)
        bookmarked = False
    else:
        # Add bookmark
        tweet.bookmarked_by.add(request.user)
        bookmarked = True

    return JsonResponse({
        'success': True,
        'bookmarked': bookmarked
    })


@login_required
def bookmarks(request):
    """View showing the user's bookmarked tweets"""
    tweets = request.user.bookmarked_tweets.order_by('-created_at')

    return render(request, 'bookmarks.html', {'tweets': tweets})
