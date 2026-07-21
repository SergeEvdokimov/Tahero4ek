# Notes

Персональный сайт-портфолио на Django: опыт работы, шахматы, документы.  
Продакшен: [tahero4ek.ru](https://tahero4ek.ru)

## Стек

| Компонент | Версия / технология |
| --------- | ---------------------------------------------------- |
| Backend | Django 4.2.27, Python 3.8+ (prod), PostgreSQL |
| Frontend | Bootstrap 5, Chart.js, статика в `notes/static_dev/` |

## Структура репозитория

```
notes/                    # Django-проект (manage.py здесь)
  chess/                  # Рейтинги, партии, timeline
  experience/             # Опыт работы, документы
  download/               # Скачивание документов
  homepage/               # Главная
  core/                   # Общие утилиты и views
  notes/                  # settings.py, urls.py
  templates/              # HTML-шаблоны
  static_dev/             # Исходники статики
  tools/                  # Локальные утилиты (smoke-тесты)
requirements/
  prod.txt                # Зависимости продакшена
  test.txt                # flake8 и т.д.
.env.example              # Шаблон переменных окружения
```

## Локальный запуск

### Требования

- Python 3.11+ (локально) / 3.8+ (VPS)
- PostgreSQL

### Установка

```bash
# из корня репозитория
cp .env.example .env          # заполнить переменные
cd notes
pip install -r ../requirements/prod.txt -r ../requirements/test.txt
python manage.py migrate
python manage.py runserver
```

Сайт: http://127.0.0.1:8000/

### Переменные окружения

См. `.env.example`. Основные:

| Переменная | Назначение |
| ---------------------- | --------------------------------- |
| `DJANGO_SECRET_KEY` | Секрет Django |
| `DJANGO_DEBUG` | `True` локально, `False` на проде |
| `DJANGO_ALLOWED_HOSTS` | Разрешённые хосты |
| `POSTGRE_*` | Подключение к PostgreSQL |

Файл `.env` не хранится в git.

## Тесты

```bash
cd notes
python manage.py test
```

## Лицензия

Приватный проект.
