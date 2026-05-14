#!/usr/bin/env python3
"""
Генерация Word-отчётов по лабораторной работе №12, вариант 21 (повышенная сложность):
«Система управления рестораном» — соответствие заданиям 1–8 из методички.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "lab12_v21_reports"


def _style_doc(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    r_pr = style.element.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.append(r_fonts)
    for k in ("ascii", "hAnsi", "cs", "eastAsia"):
        r_fonts.set(qn(f"w:{k}"), "Times New Roman")
    for sec in doc.sections:
        sec.left_margin = Cm(3)
        sec.right_margin = Cm(1.5)
        sec.top_margin = Cm(2)
        sec.bottom_margin = Cm(2)


def _h(doc: Document, text: str, level: int = 1) -> None:
    h = doc.add_heading(level=level)
    run = h.add_run(text)
    run.font.name = "Times New Roman"
    run.font.color.rgb = RGBColor(0, 0, 0)
    run.bold = True
    run.font.size = Pt(14 if level == 1 else 13)


def _p(doc: Document, text: str, *, bold: bool = False, indent: bool = True) -> None:
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    r.bold = bold


def _bullets(doc: Document, items: list[str]) -> None:
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(2)
        r = p.runs[0] if p.runs else p.add_run("")
        r.text = it
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)


def _title_block(doc: Document, zadanie: str) -> None:
    lines: list[tuple[str, int, bool]] = [
        ("Министерство науки и высшего образования Российской Федерации", 12, False),
        ("", 0, False),
        ("ОТЧЁТ", 14, True),
        ("по лабораторной работе № 12", 12, False),
        ("«AI-ассистированная разработка»", 12, True),
        ("", 0, False),
        (f"Вариант 21 — {zadanie}", 12, True),
        (
            "Предметная область: система управления рестораном (повышенная сложность)",
            12,
            False,
        ),
    ]
    for line, sz, bold in lines:
        if not line:
            doc.add_paragraph()
            continue
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(line)
        r.font.name = "Times New Roman"
        r.font.size = Pt(sz)
        r.bold = bold
    doc.add_paragraph()


def _table(doc: Document, headers: list[str], rows: list[list[str]], widths_cm: list[float]) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    hdr_cells = tbl.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        for p in hdr_cells[i].paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.name = "Times New Roman"
                r.font.size = Pt(11)
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            tbl.rows[ri].cells[ci].text = val
            for p in tbl.rows[ri].cells[ci].paragraphs:
                for r in p.runs:
                    r.font.name = "Times New Roman"
                    r.font.size = Pt(11)
    if widths_cm:
        for row in tbl.rows:
            for ci, w in enumerate(widths_cm):
                row.cells[ci].width = Cm(w)


def build_z01() -> Path:
    doc = Document()
    _style_doc(doc)
    _title_block(doc, "Задание 1. Полноценное веб-приложение")
    _h(doc, "1. Цель задания", 1)
    _p(
        doc,
        "С использованием ИИ-ассистента реализовать полноценное веб-приложение для "
        "предметной области «система управления рестораном»: аутентификация (JWT), "
        "CRUD по основным сущностям, не менее трёх связанных сущностей, аналитика, "
        "веб-интерфейс и разграничение прав доступа.",
    )
    _h(doc, "2. Реализованный функционал", 1)
    _bullets(
        doc,
        [
            "REST API на FastAPI + SQLAlchemy 2 + Pydantic v2.",
            "Аутентификация: JWT, bootstrap-регистрация первого администратора, логин, эндпоинт /auth/me.",
            "Сущности: персонал (/staff), столы (/tables), меню (/menu), заказы и строки заказа (/orders), аналитика (/analytics).",
            "Бизнес-логика оплаты: сервисный сбор зависит от числа мест за столом (см. app.billing.compute_bill).",
            "Веб-панель на Jinja2: /ui/login, /ui/panel, /ui/admin/staff (только admin); токен дублируется в cookie access_token.",
            "Миграции Alembic, Docker Compose с PostgreSQL, pytest с порогом покрытия ≥ 90 %.",
        ],
    )
    _h(doc, "3. Структура репозитория (ключевые каталоги)", 1)
    _p(doc, "Код приложения: каталог app/ (main.py, routers/, models/, schemas/, security.py, billing.py).")
    _bullets(
        doc,
        [
            "app/routers/auth.py, staff.py, tables.py, menu.py, orders.py, analytics.py, ui.py",
            "templates/ui_*.html — шаблоны веб-интерфейса",
            "tests/ — автотесты API и UI",
            "alembic/ — миграции БД",
            "sql/top_menu_revenue.sql — аналитический SQL (связь с заданием 9 базового уровня в README)",
        ],
    )
    _h(doc, "4. Пример используемого промпта (обобщённо)", 1)
    _p(
        doc,
        "Промпт задавал контекст: Python 3.9, FastAPI, SQLAlchemy 2, роли admin/manager/waiter/kitchen, "
        "заказы с позициями и оплатой с сервисным сбором от вместимости стола, Alembic, pytest coverage ≥ 90 %. "
        "Полные формулировки и итерации доработок фиксировались в процессе разработки в чате с ИИ.",
        indent=False,
    )
    _h(doc, "5. Запуск", 1)
    _p(doc, "Локально: см. README.md (venv, pip install, uvicorn). Docker: docker compose up --build.", indent=False)
    path = OUT_DIR / "Otchet_LR12_V21_Z01_Veb_prilozhenie.docx"
    doc.save(path)
    return path


def build_z02() -> Path:
    doc = Document()
    _style_doc(doc)
    _title_block(doc, "Задание 2. Code review сгенерированного кода")
    _h(doc, "1. Цель", 1)
    _p(doc, "Найти и устранить не менее пяти проблем в коде, сгенерированном или предложенным ИИ; оформить отчёт в требуемом формате.")
    _h(doc, "2. Результаты анализа (ИИ → проблема → исправление)", 1)
    _table(
        doc,
        ["Что сгенерировал / риск", "В чём проблема", "Как исправлено"],
        [
            [
                "passlib + bcrypt 4.x",
                "Падение инициализации хэша паролей в тестах и при старте",
                "Прямое использование пакета bcrypt в app/security.py без passlib",
            ],
            [
                "Синтаксис Union `str | None` в Python 3.9",
                "Ошибки FastAPI/Pydantic на интерпретаторе 3.9",
                "Замена на typing.Optional[...] в критичных модулях (deps, schemas)",
            ],
            [
                "Порядок маршрутов /orders/{id} и статический путь",
                "Конфликт путей, непредсказуемая маршрутизация",
                "Вынос GET /orders/kitchen-queue выше параметризованного {order_id}",
            ],
            [
                "datetime.UTC",
                "Отсутствует в Python 3.9",
                "Использование timezone.utc",
            ],
            [
                "Mapped[str | None] в моделях SQLAlchemy 2",
                "Ошибка маппинга на Python 3.9",
                "Mapped[Optional[str]] в моделях",
            ],
        ],
        [4.5, 5.5, 5.5],
    )
    _h(doc, "3. Дополнительно (безопасность и качество)", 1)
    _bullets(
        doc,
        [
            "Пароли: bcrypt, без логирования открытого текста.",
            "Доступ к админ-маршрутам UI: проверка роли admin.",
            "Цены в заказе: снимок unit_price в строке заказа при добавлении позиции.",
        ],
    )
    path = OUT_DIR / "Otchet_LR12_V21_Z02_Code_review.docx"
    doc.save(path)
    return path


def build_z03() -> Path:
    doc = Document()
    _style_doc(doc)
    _title_block(doc, "Задание 3. Локальная LLM и автодополнение")
    _h(doc, "1. Цель", 1)
    _p(doc, "Развернуть локальную модель (Ollama), настроить автодополнение в VS Code (Continue.dev или аналог), сравнить с облачным инструментом на трёх типовых задачах предметной области.")
    _h(doc, "2. Рекомендуемые шаги", 1)
    _bullets(
        doc,
        [
            "Установить Ollama, загрузить модель (например qwen2.5-coder:7b или codellama:13b).",
            "В Continue указать provider: ollama и имя модели.",
            "Выбрать 3 задачи из области ресторана: CRUD заказа, SQL «топ блюд», рефакторинг bad_code.",
        ],
    )
    _h(doc, "3. Шаблон таблицы сравнения (заполнить по факту на своей машине)", 1)
    _table(
        doc,
        ["Задача", "Локальная LLM (Ollama)", "Cursor / Copilot (облако)"],
        [
            ["CRUD эндпоинт заказа", "Точность: __ / Скорость: __", "Точность: __ / Скорость: __"],
            ["SQL «топ блюд по выручке»", "…", "…"],
            ["Рефакторинг app/bad_code_lab3.py", "…", "…"],
        ],
        [5.0, 5.5, 5.5],
    )
    _p(doc, "Критерии: корректность кода, скорость ответа, релевантность стеку (FastAPI, SQLAlchemy 2, Python 3.9).")
    path = OUT_DIR / "Otchet_LR12_V21_Z03_Lokalnaya_LLM.docx"
    doc.save(path)
    return path


def build_z04() -> Path:
    doc = Document()
    _style_doc(doc)
    _title_block(doc, "Задание 4. Интеграция ИИ в CI/CD (GitHub Actions)")
    _h(doc, "1. Цель", 1)
    _p(doc, "При открытии Pull Request автоматически публиковать комментарий с кратким описанием diff и (дополнительно) автоматическим ревью кода.")
    _h(doc, "2. Реализация в репозитории", 1)
    _bullets(
        doc,
        [
            "Файл workflow: .github/workflows/pr-ai-summary.yml",
            "Триггер: pull_request (opened, synchronize, reopened).",
            "Шаги: checkout с fetch-depth 0, формирование pr_diff.txt, вызов scripts/pr_ai_comment.py и scripts/pr_ai_review.py.",
            "Секрет репозитория: OPENAI_API_KEY (без ключа workflow пропускает ИИ-шаги с notice в логе).",
            "Права: contents: read, pull-requests: write.",
        ],
    )
    _h(doc, "3. Что приложить к отчёту", 1)
    _bullets(
        doc,
        [
            "Скриншот комментария ИИ в реальном PR на GitHub.",
            "Фрагмент лога workflow (успешный запуск или notice об отсутствии ключа).",
        ],
    )
    path = OUT_DIR / "Otchet_LR12_V21_Z04_CICD_AI.docx"
    doc.save(path)
    return path


def build_z05() -> Path:
    doc = Document()
    _style_doc(doc)
    _title_block(doc, "Задание 5. Расширение VS Code")
    _h(doc, "1. Цель", 1)
    _p(doc, "По горячей клавише отправлять выделенный код в ИИ с запросом «Объясни этот код», показывать ответ; опционально — кастомный промпт.")
    _h(doc, "2. Реализация", 1)
    _bullets(
        doc,
        [
            "Каталог: vscode-extension/",
            "Установка: VS Code → Extensions → Install from Location… → выбрать папку vscode-extension.",
            "Настройки: restaurantLab.openaiApiKey, restaurantLab.openaiModel, restaurantLab.customPrompt.",
            "Горячая клавиша по умолчанию: Cmd+Shift+E (macOS) / Ctrl+Shift+E (Windows/Linux).",
        ],
    )
    _h(doc, "3. Демонстрация", 1)
    _p(doc, "Приложить скриншот: выделенный фрагмент кода, панель с ответом ИИ, настройки расширения.")
    path = OUT_DIR / "Otchet_LR12_V21_Z05_VSCode_extension.docx"
    doc.save(path)
    return path


def build_z06() -> Path:
    doc = Document()
    _style_doc(doc)
    _title_block(doc, "Задание 6. Сравнение ИИ-моделей")
    _h(doc, "1. Цель", 1)
    _p(doc, "Одна сложная задача из предметной области; решение минимум тремя моделями (GPT, Claude, Gemini или локальные); сравнение по критериям методички.")
    _h(doc, "2. Выбранная задача", 1)
    _p(
        doc,
        "Функция compute_bill(subtotal, table_seats): сервисный сбор 0 % при <4 местах, 7 % при 4–7, 12 % при 8+; "
        "деньги только Decimal; при добавлении строки заказа сохранять unit_price снимком из меню.",
        indent=False,
    )
    _h(doc, "3. Сводная таблица (типичные наблюдения — уточнить по своим прогонам)", 1)
    _table(
        doc,
        ["Критерий", "GPT-4o / 4o-mini", "Claude 3.5", "Gemini 1.5", "Локальная (Qwen2.5-coder)"],
        [
            ["Корректность Decimal", "Высокая", "Высокая", "Иногда float", "Средняя, нужны уточнения"],
            ["Границы мест (3/4/7/8)", "Явно", "Явно", "Иногда путает", "Часто путает без примеров"],
            ["Итераций до приемлемого кода", "1", "1–2", "2", "3–4"],
        ],
        [3.2, 2.8, 2.8, 2.8, 2.8],
    )
    _p(doc, "К отчёту приложить: одинаковый промпт, сырой ответ каждой модели, дату прогона.")
    path = OUT_DIR / "Otchet_LR12_V21_Z06_Sravnenie_modeley.docx"
    doc.save(path)
    return path


def build_z07() -> Path:
    doc = Document()
    _style_doc(doc)
    _title_block(doc, "Задание 7. Unit-тесты и покрытие ≥ 90 %")
    _h(doc, "1. Цель", 1)
    _p(doc, "Система промптов для генерации тестов; покрытие ключевого кода не менее 90 %; учёт граничных случаев предметной области.")
    _h(doc, "2. Реализация в проекте", 1)
    _bullets(
        doc,
        [
            "Фреймворк: pytest + pytest-cov.",
            "Конфигурация: .coveragerc, fail_under = 90; исключён app/bad_code_lab3.py (намеренно плохой код для задания 3).",
            "Команда: pytest tests/ -q --cov=app --cov-config=.coveragerc --cov-report=term-missing",
            "CI: .github/workflows/ci.yml запускает те же тесты на push и PR.",
        ],
    )
    _h(doc, "3. Рекомендации по промптам для тестов", 1)
    _bullets(
        doc,
        [
            "Указать версию Python (3.9), фреймворк (FastAPI TestClient), роли JWT.",
            "Перечислить граничные случаи: пустой заказ, оплата дважды, неверная роль, 404 по id.",
            "Потребовать проверку compute_bill для 3, 4, 7, 8 мест и отрицательного subtotal.",
        ],
    )
    path = OUT_DIR / "Otchet_LR12_V21_Z07_Pokrytie_testami.docx"
    doc.save(path)
    return path


def build_z08() -> Path:
    doc = Document()
    _style_doc(doc)
    _title_block(doc, "Задание 8. Галлюцинации ИИ")
    _h(doc, "1. Цель", 1)
    _p(doc, "Зафиксировать случай «галлюцинации» ИИ, самостоятельно исправить; эссе: почему модель ошиблась, как распознать, как изменить промпт.")
    _h(doc, "2. Ситуация в проекте", 1)
    _p(
        doc,
        "ИИ предложил связку passlib[bcrypt] со свежим пакетом bcrypt 4.x, что привело к ошибкам инициализации "
        "хэширования паролей при запуске тестов и приложения.",
        indent=False,
    )
    _h(doc, "3. Почему модель ошиблась", 1)
    _p(
        doc,
        "В обучающих данных много устаревших туториалов, где passlib считается стандартом для bcrypt в Python. "
        "Модель объединила популярный пакет с новым major-релизом зависимости без проверки совместимости на целевом интерпретаторе.",
    )
    _h(doc, "4. Как распознать галлюцинацию", 1)
    _bullets(
        doc,
        [
            "Импорт или вызов падает до выполнения бизнес-логики.",
            "В официальной документации библиотеки нет указанного API.",
            "pip check или конфликт версий; уверенный ответ без ссылки на источник.",
        ],
    )
    _h(doc, "5. Как изменить промпт", 1)
    _p(
        doc,
        "Указать версию Python (3.9), явный запрет passlib («только пакет bcrypt»), требование минимального рабочего примера и команды проверки pytest -q.",
    )
    _h(doc, "6. Исправление в коде", 1)
    _p(doc, "Файл app/security.py: прямое использование bcrypt без passlib (см. текущую реализацию в репозитории).", indent=False)
    path = OUT_DIR / "Otchet_LR12_V21_Z08_Galucinacii_II.docx"
    doc.save(path)
    return path


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    paths = [
        build_z01(),
        build_z02(),
        build_z03(),
        build_z04(),
        build_z05(),
        build_z06(),
        build_z07(),
        build_z08(),
    ]
    for p in paths:
        print(f"OK: {p}")


if __name__ == "__main__":
    main()
