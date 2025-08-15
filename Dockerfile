FROM ghcr.io/astral-sh/uv:python3.12-alpine

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
ENV PIP_NO_CACHE_DIR=off
ENV PIP_DISABLE_PIP_VERSION_CHECK=on

COPY entrypoint.sh pyproject.toml ./

# Install dependencies with uv
RUN uv sync

RUN chmod +x ./entrypoint.sh

CMD ["uv", "run", "gunicorn", "tweetviewer.wsgi:application", "--bind", "0.0.0.0:5000"]
