# Анализ временных рядов

Приложение анализирует CSV: находит точечные аномалии и структурные изменения, показывает график и сохраняет результаты в SQLite.

[Открыть приложение](https://time-series-irabramovaa.mia0.amvera.tech/) · [репозиторий](https://github.com/irabramovaaa/time-series)

Для проверки можно загрузить [демонстрационный CSV](data/demo/mixed.csv).

## Установка и запуск

Проверено на Python 3.11. В Linux из корня проекта:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m flask --app app.main run --debug
```

Откройте `http://127.0.0.1:5000`. График Plotly загружается из CDN, поэтому для него нужен интернет.

Проверки и демонстрация:

```bash
.venv/bin/python -m pytest -q
.venv/bin/python scripts/run_demo.py
```

## Данные и аналитика

Для анализа загрузите CSV размером до 10 МБ со столбцами `timestamp` и `value`. Даты сортируются, повторы усредняются, пропуски обрабатываются выбранным профилем. Эти изменения отражаются в предупреждениях и метаданных. Индексы событий относятся к подготовленному ряду; результаты хранятся в `app/analysis.db`, время записи — UTC.

Сайт использует профиль `fast`: глобальный MAD с порогом 3,5 и PELT с моделью `l2`. Профиль `quality` доступен при вызове `AnalysisService`: он использует IQR с множителем 1,5, PELT `rbf`, отклоняет пропуски и принимает до 1200 наблюдений после подготовки. Ни один профиль не гарантирует более точный результат на любом ряду.

MAD и IQR не учитывают сезонность и локальную норму. Штраф PELT `l2` зависит от масштаба ряда. Усреднение повторных дат может сгладить пик, а заполнение пропусков не восстанавливает исходные значения. Подробнее — в [описании методов и экспериментов](docs/analytics.md).

## Командная обработка

Обработка одного CSV:

```bash
.venv/bin/python -m scripts.process_file data/demo/mixed.csv
```

`.venv/bin/python -m scripts.process_incoming` обрабатывает CSV из `data/incoming/` и переносит обработанные файлы в `data/processed/`. Повторы среди пакетных файлов определяются по SHA-256; загрузки с сайта эта проверка не учитывает. Не меняйте файлы во время обработки.

## Обработка по расписанию

CRON запускает `scripts.process_incoming` без браузера. Команда находит CSV в `data/incoming/`, проверяет отпечаток содержимого, анализирует новые данные и сохраняет результат в ту же SQLite-базу, которую использует сайт. После успешного сохранения файл переносится в `data/processed/`; результат доступен в истории. Ошибочный файл остаётся во входящей папке, сообщение попадает в журнал. Повторный одновременный запуск блокируется.

Для настройки откройте `crontab -e` от пользователя, у которого есть доступ к папке проекта и базе. Пример запуска каждые пять минут:

```cron
*/5 * * * * cd /home/dasha/time-series-anomaly-detection && /home/dasha/time-series-anomaly-detection/.venv/bin/python -m scripts.process_incoming >> /home/dasha/time-series-anomaly-detection/cron.log 2>&1
```

Пути и периодичность нужно заменить под своё окружение. Это пример конфигурации, а не запись точного расписания, использованного при проверке. Машина должна быть включена, а служба CRON — работать. Входящие файлы следует добавлять целиком и не изменять во время обработки. Обработка не требует запущенного веб-сервера; он нужен для просмотра результатов через сайт.
## Служба на Debian

Управление службой `time-series-anomaly-detection.service`:

```bash
sudo systemctl start time-series-anomaly-detection.service
sudo systemctl stop time-series-anomaly-detection.service
sudo systemctl restart time-series-anomaly-detection.service
sudo systemctl status time-series-anomaly-detection.service
```

Инструкции и проверенное состояние — в [документации развёртывания](docs/deployment.md).

## Структура

```text
app/main.py          маршруты Flask
app/storage.py       хранение истории в SQLite
app/analysis/        подготовка данных, детекторы и эксперименты
app/templates/       HTML-страницы
app/static/          стили и графики
scripts/             демонстрация и обработка CSV
data/demo/           демонстрационные CSV
data/results/        сохранённые результаты экспериментов
notebooks/           исследование и сравнение методов
docs/                документация
tests/               тесты
```

Дополнительно: [аналитика](docs/analytics.md), [развёртывание](docs/deployment.md), [веб-часть](docs/web.md).


Ограничение длины: профиль `fast` принимает до 10 000 наблюдений, профиль `quality` — до 1200. Проверяются исходный и подготовленный ряды. При превышении возвращается `INPUT_TOO_LONG`. Это защитный предел, а не гарантия времени расчёта.


## Участницы проекта

[irabramovaaa](https://github.com/irabramovaaa) и [dashkins169](https://github.com/dashkins169).
