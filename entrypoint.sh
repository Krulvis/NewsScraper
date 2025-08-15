#!/bin/bash

cd app

# Apply database migrations
echo "Applying database migrations..."
uv run manage.py migrate

# Create superuser if needed (non-interactively)
if [ "$DJANGO_SUPERUSER_USERNAME" ] && [ "$DJANGO_SUPERUSER_EMAIL" ] && [ "$DJANGO_SUPERUSER_PASSWORD" ]; then
    uv run manage.py createsuperuser --noinput 2>/dev/null || echo "Superuser already exists."
fi

# Start the Django development server
echo "Starting Django development server..."
uv run manage.py runserver 0.0.0.0:5000