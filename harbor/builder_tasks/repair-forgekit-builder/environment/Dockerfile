FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    bash coreutils findutils tar gzip make gcc libc6-dev sed gawk diffutils \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY app/ /app/
RUN chmod +x /app/tests/run_tests.sh
CMD ["sleep", "infinity"]
