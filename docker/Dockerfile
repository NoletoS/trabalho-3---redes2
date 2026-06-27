FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=America/Fortaleza

RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

RUN apt-get update && apt-get install -y \
    tzdata \
    python3 \
    python3-pandas \
    python3-matplotlib \
    iproute2 \
    net-tools \
    iputils-ping \
    tcpdump \
    iperf3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY rudp/ ./rudp/
COPY tcp/ ./tcp/
COPY dns/ ./dns/
COPY web/ ./web/
COPY analysis/ ./analysis/
COPY scripts/ ./scripts/
COPY logs/ ./logs/

COPY docker/tc.sh ./tc.sh

RUN chmod +x ./tc.sh

RUN mkdir -p /app/pcaps /app/downloads

CMD ["/bin/bash"]