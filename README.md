# Tender Status Tracking Service

Микросервис на FastAPI для создания тендеров и трекинга истории изменений их статуса.

## Возможности

- Создание тендера (`Черновик` / `Активен` / `Выигран` / `Проигран`)
- Обновление статуса тендера с проверкой допустимости перехода
- Автоматическое логирование каждого изменения статуса в отдельную таблицу истории:
  кто изменил (`changed_by`), когда (`changed_at`), почему (`reason`), старый и новый статус
- Получение тендера вместе с полной историей
- Получение истории отдельно

## Модель статусов

Разрешённые переходы (задаются в `models.py`, легко расширить):

```
Черновик -> Активен
Активен  -> Выигран
Активен  -> Проигран
```

Выигран/Проигран — терминальные статусы, из них переходов нет.
При попытке недопустимого перехода API вернёт `400 Bad Request`.

## Структура проекта

```
tender-tracker/
├── main.py        # FastAPI-приложение и роуты
├── models.py       # SQLAlchemy-модели: Tender, TenderStatusHistory
├── schemas.py      # Pydantic-схемы запросов/ответов
├── crud.py         # Бизнес-логика (создание, обновление статуса, история)
├── database.py     # Подключение к БД (SQLite по умолчанию)
└── requirements.txt
```

## Запуск

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

Сервис поднимется на `http://127.0.0.1:8000`.
Интерактивная документация Swagger: `http://127.0.0.1:8000/docs`.

По умолчанию используется SQLite (файл `tenders.db` создаётся автоматически).
Для Postgres достаточно поменять `DATABASE_URL` в `database.py`, например:

```python
DATABASE_URL = "postgresql://user:password@localhost:5432/tenders"
```

## Эндпоинты

### Создать тендер
```
POST /tenders
{
  "title": "Тендер на закупку ноутбуков",
  "description": "200 шт."
}
```

### Получить тендер (с историей)
```
GET /tenders/{id}
```

### Список тендеров
```
GET /tenders?skip=0&limit=100
```

### Изменить статус тендера
```
PATCH /tenders/{id}/status
{
  "new_status": "Активен",
  "changed_by": "ekaterina",
  "reason": "Прошёл модерацию"
}
```
Если переход недопустим — ответ `400` с описанием ошибки.

### История изменений статуса
```
GET /tenders/{id}/history
```

## Пример полного сценария (curl)

```bash
curl -X POST http://127.0.0.1:8000/tenders \
  -H "Content-Type: application/json" \
  -d '{"title": "Тендер на закупку ноутбуков", "description": "200 шт."}'

curl -X PATCH http://127.0.0.1:8000/tenders/1/status \
  -H "Content-Type: application/json" \
  -d '{"new_status": "Активен", "changed_by": "ekaterina", "reason": "Прошёл модерацию"}'

curl -X PATCH http://127.0.0.1:8000/tenders/1/status \
  -H "Content-Type: application/json" \
  -d '{"new_status": "Выигран", "changed_by": "ekaterina", "reason": "Победили в конкурсе"}'

curl http://127.0.0.1:8000/tenders/1/history
```

## Возможные доработки (если нужно углубить решение)

- Аутентификация и получение `changed_by` из токена, а не из тела запроса
- Alembic-миграции вместо `create_all` при старте
- Пагинация и фильтрация истории по датам/пользователю
- Тесты на pytest (happy path + недопустимые переходы)

## Запуск через Docker (docker-compose)

Поднимает три контейнера: приложение (FastAPI), базу данных (PostgreSQL) и брокер (Redis).

```bash
docker compose up --build
```

После старта:
- API: `http://localhost:8000/docs`
- Проверка живости и связности всех трёх сервисов: `http://localhost:8000/health`
  ```json
  {"app": "ok", "database": "ok", "redis": "ok"}
  ```

Данные Postgres сохраняются в volume `tender_db_data`, поэтому переживают перезапуск контейнеров.
Чтобы остановить и удалить контейнеры (данные останутся):

```bash
docker compose down
```

Чтобы удалить и данные тоже:

```bash
docker compose down -v
```

Локальный запуск без Docker (см. раздел "Запуск" выше) по-прежнему работает на SQLite —
`DATABASE_URL` берётся из переменной окружения, а без неё используется файл `tenders.db`.

## CI/CD: линтинг на каждый пуш

В `.github/workflows/lint.yml` настроен GitHub Actions workflow, который при каждом push
и pull request запускает:

- `flake8` — проверка стиля и очевидных ошибок (конфиг в `setup.cfg`)
- `black --check --diff` — проверка, что код отформатирован по стандарту black (конфиг в `pyproject.toml`)

Если код не отформатирован, шаг `black --check` упадёт и покажет diff прямо в логе Actions.
Локально привести код в порядок перед пушем:

```bash
pip install flake8 black
black .
flake8 .
```
