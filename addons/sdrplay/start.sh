#!/bin/sh
/usr/local/bin/sdrplay_apiService &
i=0
while [ ! -e '/dev/shm/Glbl\sdrSrvComShMem' ] && [ $i -lt 15 ]; do
    sleep 1
    i=$((i + 1))
done
sleep 3
