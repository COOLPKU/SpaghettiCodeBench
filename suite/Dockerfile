FROM python:3.11-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash ca-certificates gcc make golang-go \
    && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir pytest==8.3.5

WORKDIR /spcb
COPY . /spcb
ENTRYPOINT ["python", "suite/run_suite.py"]
