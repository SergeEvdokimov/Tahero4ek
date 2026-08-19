# Notes

[![CI/CD](https://github.com/SergeEvdokimov/notes/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/SergeEvdokimov/notes/actions/workflows/ci-cd.yml)

Персональный сайт-портфолио: опыт работы, шахматы, документы.  
Продакшен: [tahero4ek.ru](https://tahero4ek.ru)

Публичный UI — Next.js. API, админка, 2FA и выдача документов — Django. На проде всё крутится в Docker Compose за nginx.

## Стек

| Компонент | Версия / технология |
| --------- | ------------------- |
| Backend | Django 4.2.27, Python 3.11, DRF 3.15, Gunicorn, PostgreSQL 18 |
| Очереди | Celery 5.4, Redis 7 (брокер), `django-celery-results` |
| AI описаний | GigaChat (Sber), воркер Celery, сертификаты НУЦ Минцифры в образе |
| Frontend | Next.js 15, React 19, TypeScript (каталог `frontend/`) |
| CI/CD | GitHub Actions → rsync → Beget Docker VPS → `scripts/deploy_docker.sh` |

Инженерные отчёты: [`docs/`](docs/README.md). Политика ИБ: [`SECURITY.md`](SECURITY.md).

## Структура репозитория

```
notes/                    # Django-проект (manage.py здесь)
  chess/                  # Рейтинги, партии, GigaChat-описания, thumbs
  experience/             # Опыт работы, документы
  download/               # Скачивание документов (HMAC)
  core/                   # 2FA helpers, Telegram, CSP, Celery admin cleanup
  api/                    # DRF API для Next.js
  notes/                  # settings.py, urls.py, celery.py
  templates/              # HTML (admin, 2FA, Django 404/500)
  static_dev/             # Исходники статики Django (admin/2FA/status)
frontend/                 # Next.js (публичный сайт)
docker/                   # Dockerfiles + nginx templates
docker-compose.yml        # nginx, frontend, web, worker, redis, db
scripts/
  deploy_docker.sh        # Деплой на Beget
  install-prod-cron.sh    # cron: backup / Celery / disk / health / thumbs
  cron-backup-postgres.sh
  cron-check-celery-worker.sh
  cron-check-disk.sh
  cron-check-stale-backup.sh
  cron-check-site-health.sh
  cron-sync-lichess-thumbs.sh
  lib/ops-notify.sh       # Telegram + file cooldown for host cron alerts
  export-prod-content-fixture.sh
docs/                     # Архитектура, threat model, отчёты
.github/workflows/ci-cd.yml
```

## Compose-сервисы (prod)

| Сервис | Роль |
| ------ | ---- |
| `nginx` | TLS, маршрутизация, `/static` и `/media` |
| `frontend` | Next.js standalone |
| `web` | Django + Gunicorn |
| `worker` | Celery (описания партий через GigaChat) |
| `redis` | брокер Celery (порт наружу не публикуется) |
| `db` | PostgreSQL 18 |

## Локальный запуск

### Требования

- Python 3.11+
- PostgreSQL
- для фоновых задач на проде — Redis; локально при `DEBUG=True` Celery идёт в eager-режиме

### Установка

```bash
# из корня репозитория
cp .env.example .env          # заполнить переменные
cd notes
pip install -r ../requirements/prod.txt -r ../requirements/test.txt
python manage.py migrate
python manage.py runserver
```

Django: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)

Публичный UI (отдельный процесс):

```bash
cd frontend
cp .env.example .env.local
npm ci
npm run dev
```

Next: [http://127.0.0.1:3000](http://127.0.0.1:3000)

### Переменные окружения

См. `.env.example` (локально) и `.env.docker.example` (VPS). Файл `.env` не в git.

| Переменная | Назначение |
| ---------- | ---------- |
| `DJANGO_SECRET_KEY` | Секрет Django |
| `DJANGO_DEBUG` | `True` локально (явно в `.env`); в Docker / на проде всегда `False` |
| `DJANGO_ALLOWED_HOSTS` | Разрешённые хосты |
| `POSTGRE_*` | PostgreSQL |
| `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | Алерты (логин/2FA, сбой GigaChat, CI/CD) |
| `LICHESS_USERNAME` | Ник для импорта PGN |
| `GIGACHAT_CREDENTIALS` | Ключ GigaChat (Base64 `client_id:secret`) |
| `GIGACHAT_SCOPE` / `GIGACHAT_MODEL` | Обычно `GIGACHAT_API_PERS` и `GigaChat-3-Ultra` |
| `REDIS_PASSWORD` | Пароль Redis на проде (только буквы/цифры) |
| `CELERY_BROKER_URL` | Брокер; в Compose задаётся из `REDIS_PASSWORD` |

На проде `GIGACHAT_VERIFY_SSL` всегда `True`. В Docker-образ кладутся корневой и промежуточный сертификаты НУЦ Минцифры (`notes/chess/certs/`), без них TLS к `api.giga.chat` / `ngw.devices.sberbank.ru` не проходит.

## Шахматы и GigaChat

- Импорт партии с Lichess (staff API / админка) ставит Celery-задачу `generate_game_description`, только если публичное описание пустое — готовый текст не перезаписывается.
- Воркер ходит в GigaChat. Ошибка после повторов, сбой очереди или исчерпание квоты на повторе → статус `failed` и **Telegram-алерт** (из воркера, не из HTTP-запроса).
- Админка: один пункт **DJ Celery Panel**. Дубль Control Room и раздел Celery Results в сайдбаре скрыты; история задач — вкладка Tasks панели.
- Повтор упавших описаний на сервере:

```bash
cd /opt/notes && docker compose exec -T web python manage.py retry_failed_descriptions
```

- Живой smoke GigaChat только при `DEBUG=True`: `python manage.py smoke_description_ai`.

## Тесты

```bash
cd notes
python manage.py test
```

Frontend: `cd frontend && npm run lint && npm run build`.

## Деплой

1. **CI** — PR / push в `main` и `new_front`: Django-тесты + frontend (`npm ci` / lint / build).
2. **CD** — только push в `main`: rsync monorepo на Beget (`/opt/notes`), затем `scripts/deploy_docker.sh` (`docker compose up -d --build`).

GitHub (Settings → Secrets and variables → Actions), environment `production`:

| Тип | Имя | Значение |
| --- | --- | --- |
| Secret | `DEPLOY_HOST` | `5.35.95.243` |
| Secret | `DEPLOY_USER` | `root` |
| Secret | `DEPLOY_SSH_PRIVATE_KEY` | ключ на VPS |
| Variable | `DEPLOY_PATH` | `/opt/notes` |

На сервере `.env` и `docker/nginx/runtime.conf` rsync не перезаписывает.

Thumbs досок лежат в `media/chess/games/thumbs/` и **не** качаются на каждый запрос. После деплоя или новых партий Lichess нужен weekly cron без `--force` (см. `scripts/cron-sync-lichess-thumbs.sh`):

```bash
0 4 * * 0 cd /opt/notes && docker compose exec -T web python manage.py sync_lichess_board_thumbs >> /var/log/lichess-thumbs.log 2>&1
```

Операционные cron на VPS (`scripts/install-prod-cron.sh`, Europe/Moscow):

```bash
cd /opt/notes && bash scripts/install-prod-cron.sh
```

| Job | Расписание | Telegram |
|-----|------------|----------|
| Postgres dump | раз в 3 дня 07:00 | OK и FAIL |
| Celery ping | каждые 10 мин | worker DOWN (cooldown 60 мин в Django/Redis) |
| Диск `/` | каждый час | ≥85% warn / ≥95% crit (отдельные ключи, cooldown 60 мин) |
| Свежесть бэкапа | ежедневно 08:30 | нет `scheduled_*.dump` моложе 4 суток |
| Site health | каждые 5 мин | 3 фейла подряд `http://127.0.0.1/api/health/` |
| Lichess thumbs | вс 04:00 | — |

Host-алерты (диск / stale backup / health) шлют в Telegram через `scripts/lib/ops-notify.sh` (читают `.env`, антиспам — файлы в `/var/tmp/notes-ops`, 60 мин на ключ). Health специально на хосте, чтобы сработало даже если контейнер `web` мёртв. Дампы: `/opt/notes/backups/scheduled_*.dump` (хранятся последние **2**).

Staff ops UI (OTP): `/admin/ops/` — тёмная страница green/red, автообновление 30 с. Ссылка **Ops** в шапке Django admin. В Docker каталог хоста `backups/` монтируется в web как `/app/backups` (read-only), чтобы ops видел те же `scheduled_*.dump`, что и host-cron.

Контент-фикстура прода (опыт + шахматы, без users/OTP):

```bash
# на VPS
cd /opt/notes && bash scripts/export-prod-content-fixture.sh
# → /opt/notes/fixtures/prod_content.json

# локально (после копирования файла в notes/fixtures/)
cd notes && python manage.py load_prod_content_fixture
```
## Ветки

| Ветка | Назначение |
| ----- | ---------- |
| `main` | Продакшен (автодеплой) |
| `new_front` | Next.js frontend (CI без деплоя) |
| `dev` | Разработка |
| `feature/*` | Отдельные задачи |

## Лицензия

Приватный проект.
