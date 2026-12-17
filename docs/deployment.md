# Развёртывание

## Проверенное окружение

Проверено на Debian 12 ARM64, Python 3.11 и Gunicorn 27.0.1. Служба `time-series-anomaly-detection.service` запускает приложение на `127.0.0.1:8000`. Её unit-файл: `deploy/time-series-anomaly-detection.service`.

Проверены `systemctl stop`, `start`, `is-active` и ручной `restart`: после перезапуска служба была `active`. Главная страница и сохранённый результат `mixed.csv` открылись.

## Управление службой

Из корня проекта установите зависимости и скопируйте unit-файл:

```bash
.venv/bin/python -m pip install -r requirements.txt
sudo cp deploy/time-series-anomaly-detection.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now time-series-anomaly-detection.service
```

Для управления и проверки:

```bash
sudo systemctl stop time-series-anomaly-detection.service
sudo systemctl start time-series-anomaly-detection.service
sudo systemctl is-active time-series-anomaly-detection.service
```

Приложение доступно на `http://127.0.0.1:8000`. В unit-файле указаны пользователь `dasha` и каталог `/home/dasha/time-series-anomaly-detection`. На другой машине измените `User`, `WorkingDirectory` и пути в `ExecStart` под своё окружение.


## Amvera

Приложение опубликовано: [открыть сайт](https://time-series-irabramovaa.mia0.amvera.tech/). Проверено 17 декабря 2026 года: главная страница и `/history` отвечают HTTP 200.

В корне находится `amvera.yml`: Python 3.11, зависимости из `requirements.txt`, запуск через Gunicorn на порту 5000. Команда запуска задаёт `APP_DATA_DIR=/data`, поэтому база сохраняется в `/data/analysis.db`, а папки пакетной обработки — в `/data/incoming` и `/data/processed`. Постоянное хранилище подключается в `/data`.

Локально без этой переменной пути прежние: `app/analysis.db` и `data/`. Существующая локальная история автоматически на хостинг не переносится.

При повторном развёртывании:

1. В приложении `time-series` подключите `irabramovaaa/time-series`, ветку `main`
2. Убедитесь, что используется конфигурация `amvera.yml`, и запустите сборку
3. Проверьте логи сборки и запуска, затем откройте адрес приложения
4. Загрузите `data/demo/mixed.csv`, откройте результат из истории
5. Перезапустите приложение и проверьте, что история сохранилась

Amvera запускает веб-приложение; расписание из Debian сюда автоматически не переносится. Проверенные CRON и systemd остаются отдельной частью развёртывания на Debian.

При первой сборке внутреннее зеркало пакетов Amvera вернуло HTTP 403 при скачивании NumPy. В `requirements.txt` явно указан официальный индекс `https://pypi.org/simple`.

Сохранность истории после перезапуска отдельно не подтверждена: на момент проверки история на сайте была пустой.

Формат конфигурации: [документация Amvera](https://docs.amvera.ru/applications/environments/python-pip.html).
