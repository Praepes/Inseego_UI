#!/bin/sh
# Keep the stock display available after exit/failure, but do not start it
# while systemd is shutting down the whole device.
state=$(/bin/systemctl is-system-running 2>/dev/null)
if [ "$state" != "stopping" ]; then
    /bin/systemctl --no-block start devui.service
fi
