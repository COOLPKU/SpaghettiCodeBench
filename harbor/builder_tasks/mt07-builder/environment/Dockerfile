FROM python:3.12-slim
WORKDIR /app
COPY . /app
RUN python -m pip install --no-cache-dir pytest==8.3.5
ENV PYTHONPATH=/app:/app/app
CMD ["python", "-m", "pytest", "-q"]
