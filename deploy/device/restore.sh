#!/bin/sh
/bin/systemctl stop inseego-screen-demo.service inseego-screen.service
/bin/systemctl start devui.service
