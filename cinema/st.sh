#!/bin/sh
# Запуск сервиса в фоне, проверка и остановка
gunicorn --bind 127.0.0.1:5000 main:app &
APP_PID=$!
# раз в секунду проверяем, отвечает ли сервер, ждем не дольше 30 секунд
for i in $(seq 30); do
    curl -sf -o /dev/null http://127.0.0.1:5000/ && break
    sleep 1
done
python3 client.py
RESULT=$?
kill -TERM $APP_PID
# код завершения проверки: 0 - все верно
exit $RESULT
