##  Установка и запуск

### Предварительные требования

- Python 3.12+
- Docker и Docker Compose (опционально)
- PostgreSQL 15+ (если без Docker)
- Redis 7+ (если без Docker)

### Вариант 1: Запуск с Docker

```bash
# 1. Клонировать репозиторий
git clone <repository-url>
cd MiniCRM

# 2. Создать .env файл
cp .env.example .env

# 3. Запустить сервисы
docker-compose up -d

# 4. Применить миграции
docker-compose exec app alembic upgrade head
```


### Вариант 2: Локальный запуск

```bash
# 1. Создать виртуальное окружение
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate  # Windows

# 2. Установить зависимости
pip install -e .

# 3. Создать .env файл
cp .env.example .env

# 4. Запустить PostgreSQL и Redis
docker-compose up db redis -d

# 5. Применить миграции
alembic upgrade head

# 6. Запустить приложение
uvicorn app.main:app --reload

```

## API

### эндпоинты

#### Аутентификация
```
POST /api/v1/auth/register - Регистрация пользователя
POST /api/v1/auth/login    - Вход в систему
```

#### Организации
```
POST /api/v1/organizations              - Создать организацию
GET  /api/v1/organizations/me           - Мои организации
POST /api/v1/organizations/{id}/members - Добавить участника
```

#### Контакты
```
GET    /api/v1/contacts     - Список контактов
POST   /api/v1/contacts     - Создать контакт
GET    /api/v1/contacts/{id} - Получить контакт
PATCH  /api/v1/contacts/{id} - Обновить контакт
DELETE /api/v1/contacts/{id} - Удалить контакт
```

#### Сделки
```
GET    /api/v1/deals     - Список сделок (с фильтрами)
POST   /api/v1/deals     - Создать сделку
GET    /api/v1/deals/{id} - Получить сделку
PATCH  /api/v1/deals/{id} - Обновить сделку
DELETE /api/v1/deals/{id} - Удалить сделку
```

#### Задачи
```
GET    /api/v1/tasks     - Список задач
POST   /api/v1/tasks     - Создать задачу
GET    /api/v1/tasks/{id} - Получить задачу
PATCH  /api/v1/tasks/{id} - Обновить задачу
DELETE /api/v1/tasks/{id} - Удалить задачу
```

#### Активности
```
GET  /api/v1/deals/{deal_id}/activities - История активности
POST /api/v1/deals/{deal_id}/activities - Добавить комментарий
```

#### Аналитика
```
GET /api/v1/analytics/deals/summary - Сводка по сделкам
GET /api/v1/analytics/deals/funnel  - Воронка продаж
```

## Тестирование

### Запуск тестов

```bash

pytest

# unit-тесты
pytest tests/test_services.py

# интеграционные тесты
pytest tests/test_api.py
```

## Структура проекта

```
MiniCRM/
├── app/
│   ├── api/
│   │   └── v1/              # API endpoints
│   │       ├── __init__.py
│   │       ├── auth.py      # Аутентификация
│   │       ├── organizations.py
│   │       ├── contacts.py
│   │       ├── deals.py
│   │       ├── tasks.py
│   │       ├── activities.py
│   │       └── analytics.py
│   ├── core/                # Ядро приложения
│   │   ├── config.py        # Настройки (Pydantic Settings)
│   │   ├── database.py      # Подключение к БД
│   │   ├── security.py      # JWT, хеширование
│   │   ├── cache.py         # Redis кэш
│   │   └── exceptions.py    # Кастомные исключения
│   ├── models/              # SQLAlchemy модели
│   │   ├── user.py
│   │   ├── organization.py
│   │   ├── contact.py
│   │   ├── deal.py
│   │   ├── task.py
│   │   ├── activity.py
│   │   └── enums.py         # Enum типы
│   ├── schemas/             # Pydantic схемы
│   │   ├── auth.py
│   │   ├── organization.py
│   │   ├── contact.py
│   │   ├── deal.py
│   │   ├── task.py
│   │   ├── activity.py
│   │   └── analytics.py
│   ├── repositories/        # Слой доступа к данным
│   │   ├── base.py
│   │   ├── user.py
│   │   ├── organization.py
│   │   ├── contact.py
│   │   ├── deal.py
│   │   ├── task.py
│   │   └── activity.py
│   ├── services/            # Бизнес-логика
│   │   ├── auth.py
│   │   ├── organization.py
│   │   ├── contact.py
│   │   ├── deal.py
│   │   ├── task.py
│   │   ├── activity.py
│   │   └── analytics.py
│   ├── dependencies.py      # FastAPI dependencies
│   └── main.py              # Точка входа приложения
├── alembic/                 # Миграции БД
│   ├── versions/
│   └── env.py
├── tests/                   # Тесты
│   ├── conftest.py          # Фикстуры pytest
│   ├── test_api.py          # Интеграционные тесты
│   └── test_services.py     # Unit-тесты
├── .env.example             # Пример конфигурации
├── .ruff.toml               # Конфигурация Ruff
├── mypy.ini                 # Конфигурация mypy
├── docker-compose.yml       # Docker Compose
├── Dockerfile               # Docker образ
├── Makefile                 # Команды для разработки
├── pyproject.toml           # Зависимости проекта
└── README.md                # Этот файл
```
