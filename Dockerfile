FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production

WORKDIR /app
COPY requirements/ requirements/
RUN python -m pip install --no-cache-dir -r requirements/production.txt \
    && useradd --create-home --uid 10001 django \
    && mkdir staticfiles && chown django:django staticfiles

COPY manage.py .
COPY config/ config/
COPY apps/ apps/
USER django
EXPOSE 8000

CMD ["sh", "-c", "python manage.py collectstatic --noinput && exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers ${WEB_CONCURRENCY:-2} --access-logfile -"]
