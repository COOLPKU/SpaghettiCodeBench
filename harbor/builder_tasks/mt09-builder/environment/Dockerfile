FROM python:3.11-slim
RUN python -m pip install --no-cache-dir pytest==8.3.5
WORKDIR /app
COPY app /app
ENV PYTHONPATH=/app
