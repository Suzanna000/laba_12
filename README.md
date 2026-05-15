ФИО - Буниатян Сюзанна Смбатовна
Группа - 221131
Вариант - 21
Номер лабораторной работы - 12
Уровень сложности - повышенная и средняя

# Restaurant OS API (лаб. 12, вариант 21)

REST API на **FastAPI** для предметной области «система управления рестораном»: столы, меню, заказы, кухня (статусы позиций), персонал с ролями, аналитика, JWT-аутентификация.

## Быстрый старт (локально, SQLite)

```bash
cd lab12
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
mkdir -p data
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Откройте интерактивную документацию: `http://127.0.0.1:8000/docs`

### Первый запуск (создание администратора)

Пока в базе **нет ни одного пользователя**, доступна однократная регистрация администратора:

```http
POST /auth/register
Content-Type: application/json

{
  "email": "admin@restaurant.local",
  "password": "securepassword1",
  "full_name": "Главный админ",
  "role": "admin"
}
```

Дальше новых пользователей создаёт только админ: `POST /staff` (см. Swagger).

### Логин

```http
POST /auth/login
{"email": "admin@restaurant.local", "password": "securepassword1"}
```

В ответе `access_token` передавайте заголовком: `Authorization: Bearer <token>`.

## Docker + PostgreSQL

```bash
docker compose up --build
# или: docker-compose up --build
```

Переменные задаются в `docker-compose.yml` (`DATABASE_URL`, `JWT_SECRET`). Перед стартом API выполняется `alembic upgrade head`.

## Миграции (Alembic)

```bash
export DATABASE_URL=sqlite:///./data/restaurant.db   # или URL PostgreSQL
alembic upgrade head
```

Исходная ревизия: `alembic/versions/b23933e12905_initial_restaurant.py`.

## Тесты и покрытие

```bash
pytest tests/ -q --cov=app --cov-config=.coveragerc --cov-report=term-missing
```

Порог покрытия задан в `.coveragerc` (`fail_under`, **не менее 90%**).

## Основные эндпоинты

| Префикс | Назначение |
|-----------|------------|
| `/auth` | Регистрация (только bootstrap), логин, `/me` |
| `/staff` | CRUD персонала (роли `admin`, `manager`, `waiter`, `kitchen`) |
| `/tables` | Столы (код стола валидируется regex, см. ниже) |
| `/menu` | Позиции меню (SKU `RST` + 5 цифр) |
| `/orders` | Заказы, строки, оплата, очередь кухни `GET /orders/kitchen-queue` |
| `/analytics` | Сводка за день, топ блюд, проверка SQL `GET /analytics/health-sql` |

Пример: создать стол, меню, заказ, строку, оплатить — см. раздел «первый запуск» и `tests/test_api.py`.

## Переменные окружения

| Переменная | Описание |
|------------|----------|
| `DATABASE_URL` | SQLAlchemy URL (SQLite или `postgresql+psycopg2://...`) |
| `JWT_SECRET` | Секрет подписи JWT (длинная случайная строка в проде) |
| `APP_TITLE` | Заголовок в OpenAPI |
| `DEBUG` | `true`/`false` |

## Задание 5: сложная бизнес-логика

Расчёт счёта при оплате (`POST /orders/{id}/pay`) использует `app.billing.compute_bill`: сервисный сбор зависит от **числа мест за столом** (меньше 4 — 0%, 4–7 — 7%, 8+ — 12%). Подытог — сумма строк заказа с зафиксированной ценой `unit_price` (защита от изменения цены в меню после заказа).

## Задание 9: SQL-отчёт

Готовый запрос топа блюд: `sql/top_menu_revenue.sql`. Аналогичная логика в коде: `GET /analytics/top-menu-items`.

## Задание 10: regex

- Код стола: `^[A-Z]{2,4}-\d{3}$` (см. `app.schemas.TABLE_CODE_RE`).
- Скрипт проверки: `python scripts/test_table_code_regex.py`.

## Задание 3: «плохой» код и рефакторинг

См. `app/bad_code_lab3.py` и модуль `app/billing.py`.

## Задание 8 (code review / безопасность)

| Что было рискованно | Что сделано |
|---------------------|-------------|
| SQL-инъекции при отчётах | ORM и `text("SELECT 1")` без пользовательских данных |
| Слабые пароли в открытом виде | Хеш **bcrypt**, пароли не логируются |
| Нет контроля доступа | JWT + `require_roles` на чувствительных маршрутах |
| Подмена цены в заказе | В строке заказа сохраняется `unit_price` снимок |
| Path traversal при файлах | Файловая загрузка не используется в этом API |

## Задание 2 (повышенный): отчёт по исправлениям ИИ-кода

| ИИ сгенерировал / риск | Проблема | Как исправлено |
|------------------------|------------|----------------|
| `passlib` + новый `bcrypt` | падение инициализации bcrypt в тестах | прямое использование `bcrypt` в `app/security.py` |
| Union-типы `\|` в аннотациях | падение FastAPI/Pydantic на Python 3.9 | `Optional[...]` в критичных местах (`deps`, `schemas`) |
| Маршрут `/orders/{id}` до статического | конфликт путей | вынесен `GET /orders/kitchen-queue` выше `{order_id}` |
| `datetime.UTC` | нет в Python 3.9 | `timezone.utc` |
| SQLAlchemy `Mapped[str \| None]` | ошибка маппинга на 3.9 | `Mapped[Optional[str]]` в моделях |

## Веб-панель (Jinja2, задание 1 — полноценное приложение)

После запуска API: в браузере откройте **`http://127.0.0.1:8000/ui/login`**, войдите теми же учётными данными, что и для API. Панель показывает заказы и (для admin/manager) фрагмент персонала; **`/ui/admin/staff`** — список пользователей только для роли **admin**. JWT дублируется в cookie **`access_token`** (тот же токен работает в заголовке `Authorization: Bearer`).

## CI/CD и ИИ на Pull Request (задание 4)

- **Тесты:** `.github/workflows/ci.yml` — `pytest` и coverage при push/PR.
- **ИИ-комментарии к PR:** `.github/workflows/pr-ai-summary.yml` — при открытии/обновлении PR публикует два комментария (резюме diff и авто-ревью), если в секретах репозитория задан `OPENAI_API_KEY`. Скрипты: `scripts/pr_ai_comment.py`, `scripts/pr_ai_review.py`.

## Расширение VS Code (задание 5)

Каталог **`vscode-extension/`**: команда «Restaurant Lab: Объяснить выделение (ИИ)», горячая клавиша **Cmd+Shift+E** / **Ctrl+Shift+E**. Настройка ключа: `restaurantLab.openaiApiKey`. Подробности — в `docs/LAB12_ADVANCED.md`.

## Документация для отчёта (Ollama, сравнение моделей, эссе)

Файл **`docs/LAB12_ADVANCED.md`**: установка локальной LLM, шаблоны таблиц сравнения (локально vs Cursor, GPT vs Claude vs Gemini), развёрнутое эссе про галлюцинации, инструкции по расширению и GitHub Actions.

## Готовые отчёты

Индекс всех отчётных файлов: **`docs/REPORTS_INDEX.md`**.

**Лабораторная №12, вариант 21 (повышенная сложность):** Word-отчёты по заданиям 1–8 — каталог **`docs/lab12_v21_reports/`**, генерация: `python3 scripts/build_lab12_v21_reports.py`.

Инструкция по заливке проекта в GitHub с разбивкой на 5-6 коммитов: **`docs/GIT_UPLOAD_INSTRUCTIONS.md`**.

## Задание 8 (галлюцинации)

Кратко: см. раздел в **`docs/LAB12_ADVANCED.md`** (эссе: причина ошибки passlib+bcrypt, признаки галлюцинации, как менять промпт).

## Промпты для отчёта (пример)

Хороший: «FastAPI + SQLAlchemy 2, Python 3.9, JWT, bcrypt без passlib, роли admin/manager/waiter/kitchen, заказы с позициями и оплатой с сервисным сбором от вместимости стола, Alembic, pytest с покрытием ≥90%.»

Плохой: «Напиши ресторан на FastAPI.»
