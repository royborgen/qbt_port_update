#!/bin/bash

# Setting default value of 15 min for cron job
: ${CRON_SCHEDULE:=*/15 * * * *}

# Ensure the cron job has correct permissions
chmod 0644 /etc/cron.d/qbt_port_update

# Replace the cron schedule but keep @reboot intact
sed -i "s|^\*/15 \* \* \* \*.*|$CRON_SCHEDULE   /usr/bin/python3 /usr/local/bin/qbt_port_update.py >> /proc/1/fd/1 2>> /proc/1/fd/2|" /etc/cron.d/qbt_port_update

# Write environment variables to a file
printenv | grep -E "GLUETUN|QBITTORRENT|QBT|LOG|CRON|TZ" | sort > /etc/environment

# Ensure cron jobs can see the environment
chmod 0644 /etc/environment

# Apply the cron job as root
crontab /etc/cron.d/qbt_port_update

# Start cron daemon
cron

# Run the Python script immediately
echo "-----------------------------------------------------------------------------------------------------"
/usr/bin/python3 /usr/local/bin/qbt_port_update.py -v

# Display environment variables (hide passwords)
(cat /etc/environment | grep -v PASS; grep "PASS" /etc/environment | sed 's/\([A-Z_]*_\(PASS\|API[^=]*\)=\)[^ ]*/\1**************/' | sort

echo "-----------------------------------------------------------------------------------------------------"

/usr/bin/python3 /usr/local/bin/qbt_port_update.py >> /proc/1/fd/1 2>> /proc/1/fd/2

# Keep container running
exec tail -f /dev/null

