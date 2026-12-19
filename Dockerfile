FROM debian:trixie-slim

# Install cron, Python and Docker SDK
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        cron \
        python3 \
        python3-docker && \
    rm -rf /var/lib/apt/lists/*

# Create config directory
RUN mkdir -p /config

# Copy Python script
COPY qbt_port_update.py /usr/local/bin/qbt_port_update.py
RUN chmod 0644 /usr/local/bin/qbt_port_update.py

# Environment variables
ENV PATH_GLUETUN=/config/gluetun/forwarded_port \
    PATH_QBITTORRENT=/config/qBittorrent/qBittorrent.conf \
    QBT_CONTAINER_ID=qbittorrent \
    CREATE_LOG_FILE=yes \
    LOGFILE=/config/qbt_port_update.log \
    LOGTIMEFORMAT="%d-%m-%Y %H:%M:%S"

# Add cron job
COPY cron_job /etc/cron.d/qbt_port_update
RUN chmod 0644 /etc/cron.d/qbt_port_update && \
    crontab /etc/cron.d/qbt_port_update

# Entrypoint
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]

