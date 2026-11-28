# Курсовая работа — DevOps

## Тема №18. Словарь с примерами употребления

Серверная часть испанско-русского словаря. Приложение позволяет искать, добавлять, редактировать и удалять слова с переводами и примерами употребления.

Бэкенд написан на Python с использованием FastAPI. Для хранения данных используется SQLite, для автоматического тестирования — pytest.

## Запуск

Docker-образ приложения:

`ghcr.io/dshevard/mpei-devops-coursework:latest`

Запуск контейнера:

    docker run -d --name dictionary-backend \
      -p 127.0.0.1:8000:8000 \
      -v dictionary_data:/data \
      ghcr.io/dshevard/mpei-devops-coursework:latest

Swagger: http://localhost:8000/docs

Для хранения базы данных используется volume `dictionary_data`.

## API

| Метод | Адрес | Назначение |
|---|---|---|
| GET | /api/words | Получение списка слов |
| GET | /api/words?q=hola | Поиск |
| GET | /api/words/{id} | Получение слова |
| POST | /api/words | Добавление слова |
| PUT | /api/words/{id} | Редактирование |
| DELETE | /api/words/{id} | Удаление |
| GET | /health | Проверка состояния сервера |

## Локальный запуск

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt
    uvicorn main:create_app --factory --port 8000

## Тестирование

    python -m pytest -v

Тесты проверяют основные операции со словарём, поиск, валидацию входных данных и сохранение записей в базе.

## CI/CD

В репозитории настроены три workflow:

- tests.yml — автоматический запуск тестов при Pull Request и push в main;
- docker.yml — сборка и публикация Docker-образа в GHCR;
- pages.yml — генерация OpenAPI и публикация документации на GitHub Pages.

Docker-образ собирается для архитектур AMD64 и ARM64.

Документация API: https://dshevard.github.io/MPEI-DevOps-Coursework/