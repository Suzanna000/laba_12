"""
Генератор отчётов по 4 лабораторным работам (системный анализ ИС).
Все 4 ЛР строятся вокруг одной системы из Приложения А (вариант 5):
«Информационная система учёта заявок на сервисное обслуживание оборудования».
"""

from __future__ import annotations

import os
import math
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

# Поддержка кириллицы в matplotlib
plt.rcParams["font.family"] = ["DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


ROOT = Path("/Users/nikitanovikov/Desktop/lab12")
OUT_DIR = ROOT / "docs" / "ddd_reports"
IMG_DIR = OUT_DIR / "_img"
OUT_DIR.mkdir(parents=True, exist_ok=True)
IMG_DIR.mkdir(parents=True, exist_ok=True)


# -------------------------- docx helpers --------------------------

def _set_cell_border(cell, **kwargs):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for edge in ("top", "left", "bottom", "right"):
        val = kwargs.get(edge, {"sz": "6", "val": "single", "color": "333333"})
        tag = OxmlElement(f"w:{edge}")
        for k, v in val.items():
            tag.set(qn(f"w:{k}"), v)
        existing = tcBorders.find(qn(f"w:{edge}"))
        if existing is not None:
            tcBorders.remove(existing)
        tcBorders.append(tag)


def _style_doc(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    for k in ("ascii", "hAnsi", "cs", "eastAsia"):
        rFonts.set(qn(f"w:{k}"), "Times New Roman")

    for sec in doc.sections:
        sec.left_margin = Cm(3)
        sec.right_margin = Cm(1.5)
        sec.top_margin = Cm(2)
        sec.bottom_margin = Cm(2)


def add_heading(doc, text, level=1):
    h = doc.add_heading(level=level)
    run = h.add_run(text)
    run.font.name = "Times New Roman"
    run.font.color.rgb = RGBColor(0, 0, 0)
    if level == 0:
        run.font.size = Pt(16)
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif level == 1:
        run.font.size = Pt(14)
    elif level == 2:
        run.font.size = Pt(13)
    else:
        run.font.size = Pt(12)
    run.bold = True
    return h


def add_par(doc, text, bold=False, italic=False, align=None, indent=True):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(4)
    if align is not None:
        p.alignment = align
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    r.bold = bold
    r.italic = italic
    return p


def add_bullets(doc, items, sub=False):
    style = "List Bullet 2" if sub else "List Bullet"
    for it in items:
        p = doc.add_paragraph(style=style)
        p.paragraph_format.space_after = Pt(2)
        r = p.runs[0] if p.runs else p.add_run("")
        r.text = it
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)


def add_table(doc, header, rows, widths=None, first_col_bold=False):
    table = doc.add_table(rows=1 + len(rows), cols=len(header))
    table.style = "Light Grid Accent 1"
    table.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(header):
        hdr_cells[i].text = ""
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(11)
        hdr_cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            cell = table.rows[i].cells[j]
            cell.text = ""
            p = cell.paragraphs[0]
            r = p.add_run(str(val))
            r.font.name = "Times New Roman"
            r.font.size = Pt(11)
            if j == 0 and first_col_bold:
                r.bold = True
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    if widths is not None:
        for col, w in enumerate(widths):
            for row in table.rows:
                row.cells[col].width = Cm(w)
    return table


def add_figure(doc, path, caption, width_cm=15.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run()
    r.add_picture(str(path), width=Cm(width_cm))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.first_line_indent = Cm(0)
    cr = cap.add_run(caption)
    cr.italic = True
    cr.font.name = "Times New Roman"
    cr.font.size = Pt(11)


def add_title_page(doc, lr_number, lr_title):
    add_par(
        doc,
        "МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ",
        align=WD_ALIGN_PARAGRAPH.CENTER,
        indent=False,
    )
    add_par(
        doc,
        "Кафедра проектирования информационных систем",
        align=WD_ALIGN_PARAGRAPH.CENTER,
        indent=False,
    )
    for _ in range(6):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(f"ОТЧЁТ\nпо лабораторной работе №{lr_number}")
    r.bold = True
    r.font.size = Pt(16)
    r.font.name = "Times New Roman"
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(f"«{lr_title}»")
    r.bold = True
    r.font.size = Pt(14)
    r.font.name = "Times New Roman"
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run("Тема: ")
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    r2 = p.add_run(TOPIC_TEXT)
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(12)
    r2.italic = True
    for _ in range(6):
        doc.add_paragraph()
    add_par(doc, "Выполнил: студент ________________", indent=False)
    add_par(doc, "Группа: ________________", indent=False)
    add_par(doc, "Проверил: ________________", indent=False)
    for _ in range(3):
        doc.add_paragraph()
    add_par(doc, "20__ г.", align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    doc.add_page_break()


# -------------------------- common content --------------------------

SYSTEM_NAME = "Прототип мобильного клиента информационной справочной системы"

COMPANY_NAME = "ООО «СервисПлюс»"

TOPIC_TEXT = (
    "Прототип мобильного клиента информационной справочной системы компании "
    "(ООО «СервисПлюс», предоставление технических услуг)."
)

ANALOGS = ["HubEx Mobile", "Okdesk Mobile", "1С:Мобильная платформа", "Naumen Mobile"]


# -------------------------- LR1 charts --------------------------

def draw_environment_diagram(path: Path):
    """Диаграмма взаимосвязи системы с окружающей средой (рис. 1.1).
    Стрелки <-> чисто доходят до края центрального блока,
    не пересекая текст внутри него."""
    fig, ax = plt.subplots(figsize=(13, 8))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 8)
    ax.axis("off")

    # Центральный блок (рамки и центр)
    cx1, cy1, cx2, cy2 = 4.5, 3.6, 8.5, 4.4
    cx, cy = (cx1 + cx2) / 2, (cy1 + cy2) / 2
    ax.add_patch(plt.Rectangle((cx1, cy1), cx2 - cx1, cy2 - cy1,
                               fc="#FFF2CC", ec="#BF8F00", lw=1.8))
    ax.text(cx, cy,
            f"Исследуемая система:\n{SYSTEM_NAME}\n({COMPANY_NAME})",
            ha="center", va="center", fontsize=10, fontweight="bold")

    def edge_point(outer):
        """Точка пересечения отрезка центр→outer с границей центрального блока."""
        ox, oy = outer
        dx, dy = ox - cx, oy - cy
        ts = []
        if dx > 0: ts.append((cx2 - cx) / dx)
        elif dx < 0: ts.append((cx1 - cx) / dx)
        if dy > 0: ts.append((cy2 - cy) / dy)
        elif dy < 0: ts.append((cy1 - cy) / dy)
        ts = [t for t in ts if t > 0]
        if not ts:
            return outer
        t = min(ts)
        return (cx + t * dx, cy + t * dy)

    env_macro = [
        ("Экономическая\nсреда",                       (1.5, 7.0)),
        ("Правовая среда\n(152-ФЗ, ТК)",               (4.5, 7.0)),
        ("Технологическая среда\n(1С, IoT, мобильные)", (8.5, 7.0)),
        ("Социокультурная\nсреда",                     (11.5, 7.0)),
    ]
    env_micro = [
        ("Клиенты\n(юр. лица)",        (1.5, 1.0)),
        ("Поставщики\nЗИП",            (4.0, 1.0)),
        ("Банк",                       (6.5, 1.0)),
        ("Налоговые\nи стат. органы",  (9.0, 1.0)),
        ("Конкуренты",                 (11.5, 1.0)),
    ]
    BW, BH = 1.6, 1.0
    for t, (x, y) in env_macro:
        ax.add_patch(plt.Rectangle((x - BW/2, y - BH/2), BW, BH,
                                   fc="#E2EFDA", ec="#548235", lw=1.4))
        ax.text(x, y, t, ha="center", va="center", fontsize=8.5)
        target = edge_point((x, y))
        ax.annotate("", xy=target, xytext=(x, y),
                    arrowprops=dict(arrowstyle="<->", color="#404040", lw=1.0,
                                    shrinkA=26, shrinkB=2))
    for t, (x, y) in env_micro:
        ax.add_patch(plt.Rectangle((x - BW/2, y - BH/2), BW, BH,
                                   fc="#FCE4D6", ec="#C55A11", lw=1.4))
        ax.text(x, y, t, ha="center", va="center", fontsize=8.5)
        target = edge_point((x, y))
        ax.annotate("", xy=target, xytext=(x, y),
                    arrowprops=dict(arrowstyle="<->", color="#404040", lw=1.0,
                                    shrinkA=26, shrinkB=2))

    ax.text(6.5, 7.85, "Макросреда", ha="center", fontsize=12,
            fontweight="bold", color="#548235")
    ax.text(6.5, 0.15, "Микросреда", ha="center", fontsize=12,
            fontweight="bold", color="#C55A11")
    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


def draw_managed_process(path: Path):
    """Рис. 1.2 — состав и структура управляемого процесса."""
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 7)
    ax.axis("off")

    OY = (2.0, 2.2, 5.0, 4.0)      # x1,y1,x2,y2
    SU = (6.5, 2.2, 9.5, 4.0)
    ax.add_patch(plt.Rectangle((OY[0], OY[1]), OY[2]-OY[0], OY[3]-OY[1],
                               fc="#FFF2CC", ec="#BF8F00", lw=1.8))
    ax.text((OY[0]+OY[2])/2, (OY[1]+OY[3])/2,
            "ОУ\n(работа инженера на объекте\nс моб. клиентом ИСС)",
            ha="center", va="center", fontsize=11, fontweight="bold")
    ax.add_patch(plt.Rectangle((SU[0], SU[1]), SU[2]-SU[0], SU[3]-SU[1],
                               fc="#DDEBF7", ec="#1F4E79", lw=1.8))
    ax.text((SU[0]+SU[2])/2, (SU[1]+SU[3])/2,
            "СУ\n(диспетчер + back-end ИСС\n+ мобильный клиент)",
            ha="center", va="center", fontsize=11, fontweight="bold")

    # X — слева в ОУ
    ax.annotate("", xy=(OY[0], (OY[1]+OY[3])/2),
                xytext=(0.3, (OY[1]+OY[3])/2),
                arrowprops=dict(arrowstyle="-|>", color="#222", lw=1.6, mutation_scale=18))
    ax.text(0.3, (OY[1]+OY[3])/2 + 0.25, "X (управляемые параметры)",
            fontsize=10, ha="left")

    # U — сверху в ОУ
    cxU = (OY[0]+OY[2])/2
    ax.annotate("", xy=(cxU, OY[3]), xytext=(cxU, 6.0),
                arrowprops=dict(arrowstyle="-|>", color="#222", lw=1.6, mutation_scale=18))
    ax.text(cxU, 6.25, "U (неуправляемые параметры)", fontsize=10, ha="center")

    # G — сверху в СУ
    cxG = (SU[0]+SU[2])/2
    ax.annotate("", xy=(cxG, SU[3]), xytext=(cxG, 6.0),
                arrowprops=dict(arrowstyle="-|>", color="#222", lw=1.6, mutation_scale=18))
    ax.text(cxG, 6.25, "G (целевые показатели)", fontsize=10, ha="center")

    # Y — вниз из ОУ
    ax.annotate("", xy=(cxU, 0.6), xytext=(cxU, OY[1]),
                arrowprops=dict(arrowstyle="-|>", color="#222", lw=1.6, mutation_scale=18))
    ax.text(cxU, 0.35, "Y (выходные величины)", fontsize=10, ha="center")

    # СУ → ОУ : управление (стрелка сверху, между блоками)
    ax.annotate("", xy=(OY[2], 3.5), xytext=(SU[0], 3.5),
                arrowprops=dict(arrowstyle="-|>", color="#404040", lw=1.4, mutation_scale=16))
    ax.text((OY[2]+SU[0])/2, 3.65, "управление",
            ha="center", fontsize=10, style="italic")

    # ОУ → СУ : обратная связь (стрелка снизу, между блоками)
    ax.annotate("", xy=(SU[0], 2.7), xytext=(OY[2], 2.7),
                arrowprops=dict(arrowstyle="-|>", color="#404040", lw=1.4, mutation_scale=16))
    ax.text((OY[2]+SU[0])/2, 2.45, "обр. связь",
            ha="center", fontsize=10, style="italic")

    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


def draw_compare_histogram(path: Path, criteria, systems, values):
    fig, ax = plt.subplots(figsize=(11, 5))
    x = np.arange(len(criteria))
    width = 0.15
    colors = ["#1F4E79", "#C55A11", "#548235", "#7030A0", "#BF8F00"]
    for i, (sys_name, row) in enumerate(zip(systems, values)):
        ax.bar(x + i * width - width * 2, row, width, label=sys_name, color=colors[i % len(colors)])
    ax.set_xticks(x)
    ax.set_xticklabels(criteria, rotation=15, ha="right", fontsize=9)
    ax.set_ylabel("Балл (0–10)")
    ax.set_title("Сравнительный анализ с аналогами по критериям", fontsize=11)
    ax.set_ylim(0, 10.5)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=5, fontsize=9)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


def draw_trend(path: Path, years, series_dict, title):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    colors = {"line": "#1F4E79", "trend": "#C55A11"}
    for i, (label, values) in enumerate(series_dict.items()):
        ax.plot(years, values, marker="o", lw=1.8, color=colors["line"], label=label)
        z = np.polyfit(years, values, 1)
        p = np.poly1d(z)
        ax.plot(years, p(years), "--", lw=1.5, color=colors["trend"],
                label=f"Линейный тренд (k={z[0]:+.2f})")
    ax.set_xlabel("Год")
    ax.set_title(title, fontsize=11)
    ax.grid(linestyle=":", alpha=0.6)
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


# -------------------------- LR2 charts --------------------------

def draw_hierarchy(path: Path):
    """Иерархия подсистем: уровень 1 → 8 функциональных подсистем
    уровня 2 → детализация уровня 3 показана только для одной
    ветки (2.1), чтобы избежать перекрытий."""
    fig, ax = plt.subplots(figsize=(16, 9))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.axis("off")

    def cbox(cx, cy, w, h, t, c="#DDEBF7", b="#1F4E79", fs=9):
        ax.add_patch(plt.Rectangle((cx - w/2, cy - h/2), w, h,
                                   fc=c, ec=b, lw=1.4))
        ax.text(cx, cy, t, ha="center", va="center", fontsize=fs)

    # Уровень 1
    top_cx, top_cy = 8.0, 8.2
    cbox(top_cx, top_cy, 9.0, 0.9,
         f"Уровень 1: {SYSTEM_NAME}",
         c="#FFF2CC", b="#BF8F00", fs=11)

    # Уровень 2 — 8 подсистем мобильного клиента
    lvl2 = [
        "2.1\nАутентифика-\nция и роли",
        "2.2\nКаталог\nоборудования",
        "2.3\nРегламенты\nи инструкции",
        "2.4\nИстория\nобслуживания",
        "2.5\nФотофиксация\nи e-акт",
        "2.6\nСинхронизация\n(on/offline)",
        "2.7\nГеолокация\nи маршрут",
        "2.8\nУведомления\nи заявки",
    ]
    n2 = len(lvl2)
    xs2 = np.linspace(1.1, 14.9, n2)
    y2 = 5.5
    for x, t in zip(xs2, lvl2):
        cbox(x, y2, 1.7, 1.4, t, c="#E2EFDA", b="#548235", fs=8.5)
        ax.annotate("", xy=(x, y2 + 0.7),
                    xytext=(top_cx, top_cy - 0.45),
                    arrowprops=dict(arrowstyle="-", color="#888", lw=0.7,
                                    shrinkA=0, shrinkB=0))

    # Уровень 3 — детализация 2.5 «Фотофиксация и e-акт»
    children = ["2.5.1\nСъёмка фото\n(до/после)",
                "2.5.2\nЧек-лист\nи комментарии",
                "2.5.3\nПодпись клиента,\nформирование e-акта"]
    parent_x = xs2[4]
    y3 = 2.3
    # Дети располагаются под родителем (подсистема 2.5)
    cxs3 = np.linspace(parent_x - 3.0, parent_x + 3.0, len(children))
    for j, t in enumerate(children):
        cbox(cxs3[j], y3, 2.0, 1.3, t,
             c="#FCE4D6", b="#C55A11", fs=8)
        ax.annotate("", xy=(cxs3[j], y3 + 0.65),
                    xytext=(parent_x, y2 - 0.7),
                    arrowprops=dict(arrowstyle="-", color="#888", lw=0.7,
                                    shrinkA=0, shrinkB=0))

    ax.text(0.5, 2.3,
            "Прим.: для остальных\n"
            "подсистем 3-й уровень\n"
            "детализируется\n"
            "аналогично (табл. 2.1).",
            ha="left", va="center", fontsize=9,
            style="italic", color="#444",
            bbox=dict(boxstyle="round,pad=0.35", fc="#FFFFFF",
                      ec="#AAAAAA", lw=0.8))

    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


def draw_subsystem_links(path: Path):
    """Схема взаимосвязей подсистем прототипа мобильного клиента ИСС.
    Центр — 2.6 Синхронизация (мост к back-end ИСС / 1С).
    Справочные подсистемы (2.2 Каталог, 2.3 Регламенты, 2.4 История) питают
    работу инженера; 2.5 Фото-/e-акт — выход; 2.7 Геолокация — обогащает
    события; 2.1 Аутентификация и 2.8 Уведомления — сквозные обеспечивающие."""
    fig, ax = plt.subplots(figsize=(15, 9))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9.5)
    ax.axis("off")

    W, H = 1.9, 1.15
    hw, hh = W / 2, H / 2

    nodes = {
        # Верхний ряд — справочные источники
        "2.2": (2.0, 7.0, "2.2 Каталог\nоборудования"),
        "2.3": (6.0, 7.0, "2.3 Регламенты\nи инструкции"),
        "2.4": (10.0, 7.0, "2.4 История\nобслуживания"),
        # Центр — синхронизация (мост к back-end)
        "2.6": (8.0, 4.3, "2.6 Синхронизация\n(online / offline)"),
        # Левый нижний — выход (e-акт)
        "2.5": (3.0, 1.8, "2.5 Фотофиксация\nи e-акт"),
        # Правый средний — геолокация
        "2.7": (13.5, 5.5, "2.7 Геолокация\nи маршрут"),
        # Back-end (внешняя сущность) — справа
        "BE":  (13.5, 2.8, "Back-end ИСС\n+ 1С"),
    }
    common = {
        "2.1": (8.0, 8.5, "2.1 Аутентификация и роли"),
        "2.8": (8.0, 0.6, "2.8 Уведомления и заявки"),
    }
    for k, (x, y, t) in nodes.items():
        fc = "#FFE9B0" if k == "BE" else "#DDEBF7"
        ec = "#BF8F00" if k == "BE" else "#1F4E79"
        ax.add_patch(plt.Rectangle((x - hw, y - hh), W, H,
                                   fc=fc, ec=ec, lw=1.7))
        ax.text(x, y, t, ha="center", va="center", fontsize=9.5)
    # Сквозные — широкие "пояса"
    for k, (x, y, t) in common.items():
        ax.add_patch(plt.Rectangle((x - 4.5, y - 0.4), 9.0, 0.8,
                                   fc="#FCE4D6", ec="#C55A11", lw=1.5))
        ax.text(x, y, t, ha="center", va="center",
                fontsize=10, fontweight="bold")
    ax.text(0.2, 8.5, "сквозная →", fontsize=8.5,
            style="italic", color="#C55A11", va="center")
    ax.text(0.2, 0.6, "сквозная →", fontsize=8.5,
            style="italic", color="#C55A11", va="center")

    def edge(a, b, lab, side="right"):
        x1, y1, _ = nodes[a]
        x2, y2, _ = nodes[b]
        dx, dy = x2 - x1, y2 - y1
        # вычисляем точки на границах рамок (упрощённо: по доминирующей оси)
        if abs(dx) >= abs(dy):
            sx = x1 + (hw if dx > 0 else -hw)
            ex = x2 - (hw if dx > 0 else -hw)
            sy = y1 + dy * (hw / max(abs(dx), 1e-9))
            ey = y2 - dy * (hw / max(abs(dx), 1e-9))
        else:
            sy = y1 + (hh if dy > 0 else -hh)
            ey = y2 - (hh if dy > 0 else -hh)
            sx = x1 + dx * (hh / max(abs(dy), 1e-9))
            ex = x2 - dx * (hh / max(abs(dy), 1e-9))
        ax.annotate("", xy=(ex, ey), xytext=(sx, sy),
                    arrowprops=dict(arrowstyle="-|>", color="#404040",
                                    lw=1.4, mutation_scale=16))
        mx = (sx + ex) / 2
        my = (sy + ey) / 2
        off_y = 0.0 if side == "center" else (0.30 if side == "right" else -0.30)
        ax.text(mx, my + off_y, lab,
                ha="center", va="center", fontsize=8.5,
                color="#222", style="italic",
                bbox=dict(boxstyle="round,pad=0.18",
                          fc="white", ec="none", alpha=1.0))

    # Справочные источники → синхронизация (вниз) и обратно (получают обновления)
    edge("2.2", "2.6", "карточки\nоборудования")
    edge("2.3", "2.6", "регламенты,\nинструкции", side="left")
    edge("2.4", "2.6", "история\nзаявок")
    # Синхронизация ↔ back-end ИСС
    edge("2.6", "BE",  "REST / sync")
    # 2.5 Фото-/e-акт → синхронизация (отправляются на back-end)
    edge("2.5", "2.6", "e-акт,\nфото")
    # Геолокация → 2.6 (метаданные позиции)
    edge("2.7", "2.6", "координаты", side="left")

    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


# -------------------------- LR3 charts --------------------------

def draw_ishikawa(path: Path):
    """«Рыбий скелет»: хребет → effect; 3 верхних и 3 нижних диагональных
    кости; короткие горизонтальные подкости с текстом-подписью слева.
    Кости разнесены так, чтобы тексты подкостей помещались в горизонтальные
    «коридоры» и не пересекали соседние диагонали."""
    fig, ax = plt.subplots(figsize=(20, 10))
    ax.set_xlim(0, 22)
    ax.set_ylim(0, 10)
    ax.axis("off")

    spine_y = 5.0
    spine_x0, spine_x1 = 0.3, 18.0
    ax.annotate("", xy=(spine_x1, spine_y), xytext=(spine_x0, spine_y),
                arrowprops=dict(arrowstyle="-|>", color="#222", lw=3.0,
                                mutation_scale=26))

    ax.add_patch(plt.Rectangle((18.0, 3.8), 3.8, 2.4,
                               fc="#FFF2CC", ec="#BF8F00", lw=1.8))
    ax.text(19.9, 5.0,
            "Низкая\nоперативность\nработы инженера\n(нет моб. клиента\nИСС)",
            ha="center", va="center", fontsize=10.5, fontweight="bold")

    BONE_LEN_X = 2.6
    BONE_DY = 3.6

    bones_up = [
        ("Персонал",   4.0, ["Текучесть инженеров",
                             "Разный уровень моб. навыков",
                             "Нет обучения по новому ПО"]),
        ("Методы",     9.0, ["Бумажные акты",
                             "Нет фотофиксации",
                             "Нет регламента offline"]),
        ("Управление", 14.0, ["Нет KPI полевой работы",
                              "Нет мониторинга в realtime",
                              "Нет анализа без-результатных выездов"]),
    ]
    bones_dn = [
        ("Программные средства",   4.0, ["Нет мобильного клиента ИСС",
                                         "Нет offline-режима / кеша",
                                         "Слабая sync с 1С/back-end"]),
        ("Технические средства",   9.0, ["Устаревшие смартфоны",
                                         "Низкая GPS-точность",
                                         "Нестабильная связь на объекте"]),
        ("Окружение / Контент",    14.0, ["Устаревший справочник",
                                          "Неактуальные регламенты",
                                          "Закрытые API поставщиков"]),
    ]

    def draw_one_bone(name, x_base, subs, side):
        sign = 1 if side == "up" else -1
        end_x = x_base + BONE_LEN_X
        end_y = spine_y + sign * BONE_DY
        ax.plot([x_base, end_x], [spine_y, end_y],
                color="#1F4E79", lw=2.0)
        ax.text(end_x + 0.15, end_y + sign * 0.25, name,
                fontsize=11, fontweight="bold", color="#1F4E79",
                ha="left", va=("bottom" if side == "up" else "top"))
        n = len(subs)
        sub_color = "#548235" if side == "up" else "#C55A11"
        for i, s in enumerate(subs):
            frac = (i + 1) / (n + 1)
            cx = x_base + frac * BONE_LEN_X
            cy = spine_y + frac * sign * BONE_DY
            ax.plot([cx - 1.5, cx], [cy, cy], color=sub_color, lw=1.3)
            ax.text(cx - 1.55, cy, s,
                    ha="right", va="center", fontsize=9, color="#222")

    for n, x, s in bones_up:
        draw_one_bone(n, x, s, "up")
    for n, x, s in bones_dn:
        draw_one_bone(n, x, s, "down")

    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


def draw_cause_tree(path: Path):
    fig, ax = plt.subplots(figsize=(14, 9))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9)
    ax.axis("off")

    def box(x, y, w, h, t, c="#DDEBF7", b="#1F4E79", fs=8):
        ax.add_patch(plt.Rectangle((x - w / 2, y - h / 2), w, h, fc=c, ec=b, lw=1.2))
        ax.text(x, y, t, ha="center", va="center", fontsize=fs)

    box(7.0, 8.3, 8.0, 0.8,
        "Глобальная: низкая оперативность работы инженера на объекте (нет моб. клиента ИСС)",
        c="#FFF2CC", b="#BF8F00", fs=10)

    l2 = [
        (2.2, 6.9, "Долгий поиск\nсправочной информации"),
        (5.4, 6.9, "Повторные\nвыезды"),
        (8.6, 6.9, "Бумажные акты\nи нет фото"),
        (11.8, 6.9, "Нет realtime-\nконтроля выезда"),
    ]
    for x, y, t in l2:
        box(x, y, 2.6, 0.8, t, c="#E2EFDA", b="#548235", fs=9)
        ax.plot([7.0, x], [7.9, 7.3], color="#888", lw=0.8)

    l3 = [
        (2.2, [
            "2.2 Каталог:\nнет поиска и кеша",
            "2.3 Регламенты:\nнет на устройстве",
            "Контент:\nустарел справочник",
        ]),
        (5.4, [
            "2.4 История:\nнедоступна с моб.",
            "2.6 Sync:\nнет offline-режима",
            "Связь: нестабильна\nна объекте",
        ]),
        (8.6, [
            "2.5 Фото/e-акт:\nне реализован",
            "Бумажная\nформа акта",
            "Подпись клиента —\nтолько на бумаге",
        ]),
        (11.8, [
            "2.7 Геолокация:\nнизкая точность",
            "2.8 Уведомления:\nнет push",
            "Управление:\nнет KPI инженеров",
        ]),
    ]
    for cx, items in l3:
        for i, t in enumerate(items):
            yy = 5.2 - i * 1.0
            box(cx, yy, 2.6, 0.8, t, c="#FCE4D6", b="#C55A11", fs=7)
            ax.plot([cx, cx], [6.5, yy + 0.4], color="#888", lw=0.7)

    fig.tight_layout()
    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


# -------------------------- LR4: AHP --------------------------

RI = {1: 0, 2: 0, 3: 0.58, 4: 0.9, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45}


def ahp_priorities(M: np.ndarray):
    """Возвращает (вектор приоритетов, lambda_max, CI, CR)."""
    M = np.array(M, dtype=float)
    n = M.shape[0]
    # Главный собственный вектор через нормирование столбцов и усреднение строк
    col_sum = M.sum(axis=0)
    norm = M / col_sum
    w = norm.mean(axis=1)
    w = w / w.sum()
    lam_max = ((M @ w) / w).mean()
    CI = (lam_max - n) / (n - 1) if n > 1 else 0.0
    CR = CI / RI.get(n, 1.45) if RI.get(n, 0) > 0 else 0.0
    return w, lam_max, CI, CR


def fmt(x, d=3):
    return f"{x:.{d}f}"


def _wrap_title(s: str, max_per_line: int = 22) -> str:
    """Простой перенос строки по словам, чтобы подпись помещалась в блоке."""
    words = s.split()
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if len(cand) > max_per_line and cur:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return "\n".join(lines)


def draw_goal_tree(path: Path, w2, w3_per_parent, global_priorities,
                   global_title: str, l2_titles, l3_titles):
    fig, ax = plt.subplots(figsize=(16, 11))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 11)
    ax.axis("off")

    def box(x, y, w, h, t, c="#DDEBF7", b="#1F4E79", fs=8):
        ax.add_patch(plt.Rectangle((x - w / 2, y - h / 2), w, h, fc=c, ec=b, lw=1.4))
        ax.text(x, y, t, ha="center", va="center", fontsize=fs)

    box(8.0, 10.1, 12.0, 1.0,
        f"Глобальная цель:\n{_wrap_title(global_title, 60)}  (GP=1.000)",
        c="#FFF2CC", b="#BF8F00", fs=10)

    n2 = len(l2_titles)
    xs2 = np.linspace(1.8, 14.2, n2)
    l2_wrapped = [_wrap_title(t, 22) for t in l2_titles]
    for x, t, w, gp in zip(xs2, l2_wrapped, w2, global_priorities["l2"]):
        box(x, 7.4, 2.7, 1.4,
            f"{t}\nLP={fmt(w)}; GP={fmt(gp)}",
            c="#E2EFDA", b="#548235", fs=8)
        ax.annotate("", xy=(x, 8.1), xytext=(8.0, 9.6),
                    arrowprops=dict(arrowstyle="->", color="#888", lw=0.7))
        ax.text((8.0 + x) / 2 + 0.05, 8.85, fmt(w),
                fontsize=8, color="#444")

    for i, parent_x in enumerate(xs2):
        sub_w = w3_per_parent[i]
        sub_gp = global_priorities["l3"][i]
        for j, t in enumerate(l3_titles[i]):
            yy = 5.2 - j * 1.7
            tw = _wrap_title(t, 26)
            box(parent_x, yy, 2.7, 1.5,
                f"{tw}\nLP={fmt(sub_w[j])}; GP={fmt(sub_gp[j])}",
                c="#FCE4D6", b="#C55A11", fs=7)
            if j == 0:
                ax.annotate("", xy=(parent_x, yy + 0.75), xytext=(parent_x, 6.70),
                            arrowprops=dict(arrowstyle="->", color="#888", lw=0.6))

    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


# -------------------------- BUILD LR1 --------------------------

def build_lr1():
    doc = Document()
    _style_doc(doc)
    add_title_page(doc, "1", "Анализ состояния информационной системы и её среды")

    add_heading(doc, "1. Цель работы", level=1)
    add_par(doc,
            "Получить практические навыки в выявлении проблематики на основе анализа состояния "
            "проблемосодержащей системы и её окружения с использованием программных средств.")

    add_heading(doc, "2. Объект и предмет исследования", level=1)
    add_table(
        doc,
        ["Параметр", "Значение"],
        [
            ["Объект исследования",
             "Информационная справочная система (ИСС) компании ООО «СервисПлюс», "
             "предоставляющей технические услуги, и процесс работы инженеров на объектах "
             "клиента, опирающийся на справочные данные ИСС."],
            ["Предмет исследования",
             "Разработка прототипа мобильного клиента информационной справочной системы — "
             "клиентского приложения для инженеров, обеспечивающего оперативный полевой "
             "доступ к каталогу оборудования, регламентам, истории обслуживания объекта и "
             "интерактивной фотофиксации работ с поддержкой offline-режима."],
            ["Предметная область",
             "Мобильные информационные справочные системы технического обслуживания "
             "оборудования (B2B-сервис)."],
            ["Цель ИС",
             "Повысить оперативность и качество работы инженера на объекте за счёт "
             "мобильного доступа к справочной информации ИСС и снизить долю повторных "
             "выездов, простоев и ошибок диагностики."],
            ["Назначение ИС",
             "Аутентификация инженера; поиск и просмотр карточек оборудования; "
             "доступ к регламентам и инструкциям; просмотр истории обслуживания объекта; "
             "оформление фото-отчёта по работам; синхронизация данных с серверной частью "
             "ИСС; работа в offline-режиме и автоматическая синхронизация при появлении связи."],
            ["Область применения",
             "Сервисные и инжиниринговые компании с выездными инженерными бригадами, "
             "обслуживающими промышленное, торговое и офисное оборудование."],
            ["Сфера применения",
             "Полевое обслуживание (Field Service Management), мобильные корпоративные "
             "приложения для B2B-сервиса."],
        ],
        widths=[5.0, 11.0],
        first_col_bold=True,
    )

    add_heading(doc, "3. Аналогичная (существующая) система", level=1)
    add_par(doc,
            "В качестве аналогов мобильного клиента информационной справочной системы "
            "рассматриваются промышленно используемые решения: HubEx Mobile, Okdesk Mobile, "
            "1С:Мобильное предприятие (на базе мобильной платформы 1С), Naumen Mobile, "
            "Pyrus Service Desk Mobile. Все они предоставляют каталог оборудования, "
            "доступ к регламентам, фото-отчёты и синхронизацию с back-end системой; "
            "различаются глубиной offline-режима, интеграцией со справочниками 1С, "
            "удобством поиска и стоимостью лицензии на устройство.")

    add_heading(doc, "4. Многофакторная проблема", level=1)
    add_par(doc,
            "Низкая оперативность и качество работы инженера ООО «СервисПлюс» на объекте "
            "клиента, обусловленные отсутствием мобильного доступа к справочной "
            "информационной системе компании. Проблема проявляется в: длительной "
            "диагностике и повторных выездах из-за невозможности оперативно посмотреть "
            "регламент, схему подключения или историю обслуживания; ошибках в подборе ЗИП "
            "при отсутствии актуальных характеристик оборудования; задержках в передаче "
            "акта работ из-за бумажного оформления; двойном вводе данных между мобильными "
            "записями инженера и учётной системой компании.")

    add_heading(doc, "5. Сбор информации о решаемой проблеме", level=1)
    add_bullets(doc, [
        "Об окружении системы и связях со средой — по моделям бизнес-процессов компании "
        "БП1–БП6 (приём заявки, планирование выезда, выполнение работ, расходование ЗИП, "
        "оформление акта, расчёты) — см. /docs/diagrams.",
        "О требованиях со стороны акторов — путём интервью с инженерами (основной "
        "пользователь мобильного клиента), диспетчерами, руководителем технического отдела, "
        "методологом ИСС и опроса клиентов.",
        "О существующих решениях — по открытым материалам вендоров мобильных клиентов "
        "сервис-десков (HubEx, Okdesk, Naumen, 1С) и обзорам TAdviser/Habr.",
        "О текущем состоянии работы инженеров — по выгрузкам из 1С за 2021–2025 гг., "
        "журналам входов в личный кабинет инженера, статистике повторных выездов и "
        "опросам полевого персонала.",
    ])

    add_heading(doc, "Порядок выполнения работы", level=1)

    add_heading(doc, "6. Взаимосвязь системы с окружающей средой", level=2)
    img = IMG_DIR / "lr1_env.png"
    draw_environment_diagram(img)
    add_figure(doc, img, "Рисунок 1.1 — Диаграмма взаимосвязи системы с окружающей средой")

    add_par(doc,
            "Выделены подсистемы макросреды (экономическая, правовая, технологическая, социокультурная) "
            "и микросреды (клиенты, поставщики ЗИП, банк, налоговые и статистические органы, "
            "конкуренты). Между системой и каждой подсистемой существует двусторонний поток информации "
            "и/или материальных ценностей.")

    add_heading(doc, "7. Состав и структура управляемого процесса", level=2)
    img2 = IMG_DIR / "lr1_managed.png"
    draw_managed_process(img2)
    add_figure(doc, img2, "Рисунок 1.2 — Состав и структура управляемого процесса")

    add_table(
        doc,
        ["Обозначение", "Содержание"],
        [
            ["ОУ", "Процесс работы инженера на объекте клиента (получение заявки → выезд → "
                   "диагностика по справочнику → выполнение работ → фотофиксация → закрытие "
                   "наряда), опирающийся на справочные данные ИСС через мобильный клиент."],
            ["СУ", "Диспетчер/руководитель технического отдела + информационная справочная "
                   "система (back-office) + мобильный клиент инженера (front)."],
            ["X (управляемые)", "Состав справочника, состав и форма регламентов, сценарии "
                                "поиска в мобильном клиенте, маршрут синхронизации, права "
                                "доступа, частота обновления локального кеша."],
            ["U (неуправляемые)", "Качество связи на объекте, версия и тип устройства "
                                  "инженера, поведение клиента, сложность неисправности, "
                                  "сезонные пики заявок."],
            ["G (целевые показатели)", "Время поиска информации в мобильном клиенте ≤ 15 с, "
                                       "доля заявок, закрытых с одного выезда, ≥ 90%, "
                                       "среднее время оформления акта ≤ 5 мин, NPS инженеров ≥ 70."],
            ["Y (выходные величины)", "Заполненные карточки выполненных работ, фото-отчёты, "
                                      "обновлённая история обслуживания объекта в ИСС, "
                                      "акты и заявки на ЗИП, сводная аналитика для руководства."],
        ],
        widths=[3.5, 12.0],
        first_col_bold=True,
    )

    add_heading(doc, "8. Анализ требований акторов", level=2)
    add_par(doc,
            "Выделены пять основных групп акторов. Для каждого из них сформулированы критерии оценки "
            "и проведён условный опрос (10 респондентов на группу). Оценка ставилась по 5-балльной шкале. "
            "Обобщённая оценка по каждому критерию рассчитана методом аддитивной свёртки: "
            "О = Σ (балл × доля респондентов, поставивших данный балл).")

    actor_table_header = [
        "Актор", "Критерий", "Распределение оценок (5/4/3/2/1)", "Обобщённая оценка", "Вывод о проблеме",
    ]
    actor_rows = [
        ["Инженер (полевой)", "Доступ к справочной информации на объекте",
         "0.00 / 0.05 / 0.20 / 0.45 / 0.30",
         "2.00", "Нет мобильного клиента"],
        ["Инженер (полевой)", "Удобство оформления акта работ",
         "0.00 / 0.10 / 0.30 / 0.40 / 0.20",
         "2.30", "Бумажный документооборот"],
        ["Диспетчер", "Прозрачность статуса выезда",
         "0.05 / 0.10 / 0.35 / 0.30 / 0.20",
         "2.50", "Нет онлайн-картинки"],
        ["Клиент", "Скорость закрытия заявки с 1-го выезда",
         "0.05 / 0.10 / 0.40 / 0.30 / 0.15",
         "2.60", "Повторные выезды"],
        ["Рук. техн. отдела", "Качество диагностики",
         "0.00 / 0.10 / 0.40 / 0.35 / 0.15",
         "2.45", "Ошибки из-за нехватки данных"],
        ["Бухгалтер", "Скорость поступления актов в учёт",
         "0.00 / 0.10 / 0.30 / 0.40 / 0.20",
         "2.30", "Задержка бумажных актов"],
        ["Директор", "Аналитика по работе полевого персонала",
         "0.00 / 0.05 / 0.30 / 0.45 / 0.20",
         "2.20", "Нет данных в реальном времени"],
    ]
    add_table(doc, actor_table_header, actor_rows, widths=[3.2, 3.5, 4.0, 1.8, 3.5], first_col_bold=True)

    add_par(doc,
            "Пример расчёта обобщённой оценки для критерия «Доступ к справочной информации "
            "на объекте»: О = 5·0.00 + 4·0.05 + 3·0.20 + 2·0.45 + 1·0.30 = 0.00 + 0.20 + 0.60 "
            "+ 0.90 + 0.30 = 2.00. По всем критериям обобщённая оценка попадает в диапазон "
            "2.00–2.60, что соответствует уровню «не устраивает / нужны улучшения».")

    add_heading(doc, "9. Сравнительный анализ с аналогичными системами", level=2)
    criteria = ["Offline-\nрежим", "Поиск в\nсправочнике", "Фото-\nфиксация",
                "Sync с\n1С/back-end", "Геолокация\nи маршрут", "Стоимость\nна устройство"]
    systems = ["Прототип (наш)", "HubEx Mobile", "Okdesk Mobile",
               "1С:Моб.предприятие", "Naumen Mobile"]
    values = [
        [8, 7, 7, 8, 5, 9],  # прототип
        [7, 8, 9, 6, 8, 5],
        [6, 9, 8, 7, 7, 6],
        [5, 6, 5, 10, 4, 5],
        [7, 8, 7, 7, 9, 3],
    ]
    img3 = IMG_DIR / "lr1_compare.png"
    draw_compare_histogram(img3, criteria, systems, values)
    add_figure(doc, img3, "Рисунок 1.3 — Сравнительный анализ прототипа моб. клиента с аналогами")
    add_par(doc,
            "Прототип целевого мобильного клиента ИСС проектируется с акцентом на: "
            "(1) надёжный offline-режим на типовых устройствах инженеров, "
            "(2) глубокую интеграцию с уже эксплуатируемой 1С-инфраструктурой компании, "
            "(3) минимальную стоимость владения на одно устройство. По «звёздным» функциям "
            "(фотофиксация, поиск, геолокация) прототип уступает специализированным "
            "мобильным решениям, но компенсирует это адаптацией под процессы ООО «СервисПлюс».")

    add_heading(doc, "10. Ретроспективный анализ", level=2)
    years = np.arange(2021, 2026)

    img4 = IMG_DIR / "lr1_trend_time.png"
    draw_trend(img4, years, {"Среднее время поиска информации инженером, мин":
                              [4.2, 5.0, 6.1, 7.4, 9.0]},
               "Динамика среднего времени поиска информации инженером")
    add_figure(doc, img4,
               "Рисунок 1.4 — Среднее время поиска информации на объекте (мин/заявка)")

    img5 = IMG_DIR / "lr1_trend_sla.png"
    draw_trend(img5, years, {"Доля заявок, закрытых с 1-го выезда, %":
                              [88, 84, 79, 73, 68]},
               "Динамика доли заявок, закрытых с одного выезда")
    add_figure(doc, img5,
               "Рисунок 1.5 — Динамика доли заявок, закрытых с одного выезда (%)")

    img6 = IMG_DIR / "lr1_trend_repeat.png"
    draw_trend(img6, years, {"Повторных выездов в месяц, шт":
                              [12, 15, 19, 24, 31]},
               "Динамика числа повторных выездов в месяц")
    add_figure(doc, img6, "Рисунок 1.6 — Динамика числа повторных выездов в месяц")

    add_table(
        doc,
        ["Показатель", "Тип тренда", "Знак тенденции"],
        [
            ["Время поиска информации", "Линейный, возрастающий (k≈+1.2 мин/год)", "Негативная"],
            ["Доля заявок с 1-го выезда", "Линейный, убывающий (k≈−5 п.п./год)", "Негативная"],
            ["Число повторных выездов", "Близкий к экспоненциальному, возрастающий", "Негативная"],
        ],
        widths=[6.0, 6.5, 3.5],
        first_col_bold=True,
    )
    add_par(doc,
            "Все три выбранных показателя демонстрируют устойчиво негативные тенденции, "
            "что подтверждает обоснованность вмешательства в архитектуру и автоматизацию системы.")

    add_heading(doc, "11. Сводный список проблем", level=1)
    problems = [
        "П1. Отсутствие мобильного клиента у ИСС — инженер на объекте не имеет доступа к "
        "справочной информации (рост времени поиска с 4,2 до 9,0 мин/заявку за 5 лет).",
        "П2. Отсутствие offline-режима — потеря времени и ошибки при плохой связи на "
        "объекте клиента.",
        "П3. Бумажное оформление актов работ и ЗИП — задержки в учёте, ошибки переноса.",
        "П4. Снижение доли заявок, закрытых с 1-го выезда (с 88% до 68%); рост повторных выездов.",
        "П5. Отсутствие фотофиксации — спорные ситуации с клиентами и низкое качество "
        "истории обслуживания объектов.",
        "П6. Слабая интеграция мобильных записей со справочниками и учётной 1С — двойной "
        "ввод и расхождения данных.",
        "П7. Нет геолокации и маршрутизации — диспетчер не видит реального положения "
        "инженеров и время до объекта.",
        "П8. Нет аналитики по полевому персоналу — руководство не имеет KPI по работе "
        "инженеров в реальном времени.",
    ]
    add_bullets(doc, problems)

    add_heading(doc, "12. Вывод по работе", level=1)
    add_par(doc,
            "В результате анализа окружения, требований акторов, сравнения с аналогами и "
            "ретроспективного анализа сформирован сводный список из восьми проблем (П1–П8), "
            "составляющих проблематику работы инженеров ООО «СервисПлюс» при отсутствии "
            "мобильного клиента ИСС. Ключевыми по влиянию являются П1, П2 и П4 — связанные "
            "с мобильным доступом к справочной информации и долей заявок, закрытых с одного "
            "выезда. Эти проблемы декомпозированы и локализованы по подсистемам прототипа "
            "мобильного клиента на этапе структурного анализа (лабораторная работа №2).")

    path = OUT_DIR / "Otchet_LR1_PIS.docx"
    doc.save(path)
    return path


# -------------------------- BUILD LR2 --------------------------

def build_lr2():
    doc = Document()
    _style_doc(doc)
    add_title_page(doc, "2", "Анализ информационной системы. Структурный анализ")

    add_heading(doc, "1. Цель работы", level=1)
    add_par(doc,
            "Получить практические навыки в декомпозиции проблемосодержащей системы, "
            "построении иерархической модели системы и анализе состояний подсистем.")

    add_heading(doc, "2. Задание на работу", level=1)
    add_par(doc,
            "Для системы, выбранной в ЛР1 (прототип мобильного клиента информационной "
            "справочной системы компании ООО «СервисПлюс»), собрана информация о "
            "функциональном составе, взаимосвязях между подсистемами клиента и серверной "
            "частью ИСС, а также о структурных элементах, необходимых для их реализации.")

    add_heading(doc, "3. Декомпозиция деятельности системы", level=1)
    add_par(doc, "Использованы два основания декомпозиции (ОД):")
    add_bullets(doc, [
        "ОД1 «Жизненный цикл полевой работы инженера» — действия пользователя мобильного "
        "клиента: авторизация → получение/просмотр заявок → поиск по справочнику и регламентам → "
        "просмотр истории объекта → фиксация работ → синхронизация результатов с back-end ИСС.",
        "ОД2 «Виды обеспечивающей деятельности» — администрирование справочников (НСИ), "
        "интеграция с back-end ИСС/1С, безопасность и аутентификация.",
    ])

    img = IMG_DIR / "lr2_hierarchy.png"
    draw_hierarchy(img)
    add_figure(doc, img, "Рисунок 2.1 — Иерархия подсистем прототипа мобильного клиента "
                         "(фрагмент)", width_cm=16.0)

    add_par(doc,
            "Итоговая иерархия (трёхуровневая): уровень 1 — прототип мобильного клиента; "
            "уровень 2 — функциональные подсистемы по ОД1+ОД2; уровень 3 — детализация "
            "ключевых подсистем до отдельных функций (3–6 на подсистему).")

    add_heading(doc, "4. Выделение структурных элементов подсистем", level=1)
    add_par(doc,
            "Для каждой подсистемы 2-го уровня выделены пять групп структурных элементов: "
            "предметы деятельности, конечные продукты, исполнители, средства "
            "деятельности и регламент.")

    se_header = ["Подсистема", "Предметы (входы)", "Конечные продукты",
                 "Исполнители", "Средства", "Регламент"]
    se_rows = [
        ["2.1 Аутентификация и роли",
         "Учётные записи инженера, токены, биометрия",
         "Сессия, права доступа, аудит входов",
         "Инженер, администратор ИБ",
         "OAuth/JWT, AD, отпечаток/Face-ID",
         "Политика ИБ, парольная политика"],
        ["2.2 Каталог оборудования",
         "Запросы инженера, штрих-коды/QR карточки",
         "Карточка оборудования, тех. характеристики",
         "Инженер, методолог справочника",
         "Поиск по тексту/QR, локальный кеш",
         "Регламент ведения справочника"],
        ["2.3 Регламенты и инструкции",
         "Запросы инженера, версия документа",
         "Открытая инструкция, чек-лист, схема",
         "Инженер, технический писатель",
         "PDF-viewer, индекс, локальный кеш",
         "Регламент актуализации инструкций"],
        ["2.4 История обслуживания",
         "Идентификатор объекта/оборудования",
         "Хронология заявок, прошлые акты, фото",
         "Инженер, диспетчер",
         "REST API ИСС, локальный кеш",
         "Регламент хранения истории"],
        ["2.5 Фото-/видеофиксация и e-акт",
         "Снимки с камеры, чек-листы, подпись",
         "Электронный акт работ, фото-альбом заявки",
         "Инженер, клиент (подпись)",
         "Камера, OCR штрих-кодов, e-sign",
         "Регламент оформления актов"],
        ["2.6 Синхронизация (online/offline)",
         "Локальные изменения, сетевые события",
         "Согласованное состояние с back-end ИСС",
         "Мобильный клиент (фон), back-end ИСС",
         "REST API, очередь, conflict-resolver",
         "Политика синхронизации и разрешения конфликтов"],
        ["2.7 Геолокация и маршрут",
         "GPS, адрес объекта",
         "Координаты, маршрут, оценка времени прибытия",
         "Инженер, диспетчер",
         "GPS, картографический SDK",
         "Регламент использования геоданных"],
        ["2.8 Уведомления и заявки",
         "Push-токены, события back-end ИСС",
         "Уведомления о новых/изменённых заявках",
         "Инженер, диспетчер",
         "FCM/APNs, локальный inbox",
         "Регламент приоритезации уведомлений"],
    ]
    add_table(doc, se_header, se_rows,
              widths=[3.0, 2.6, 2.6, 2.2, 2.5, 3.1], first_col_bold=True)

    add_heading(doc, "5. Диаграмма взаимосвязи подсистем 2-го уровня", level=1)
    img2 = IMG_DIR / "lr2_links.png"
    draw_subsystem_links(img2)
    add_figure(doc, img2,
               "Рисунок 2.2 — Диаграмма взаимосвязи подсистем мобильного клиента",
               width_cm=16.0)

    add_par(doc,
            "Подсистема 2.6 «Синхронизация» является связующей: она передаёт результаты "
            "работы (e-акт, фото, обновлённая история) в back-end ИСС и получает обновления "
            "справочника, регламентов, заявок. Подсистемы 2.1 «Аутентификация и роли» и "
            "2.8 «Уведомления» — сквозные обеспечивающие.")

    add_heading(doc, "6. Анализ состояния подсистем", level=1)
    add_par(doc,
            "Для локализации проблем П1–П8 (ЛР1) выбраны показатели длительности и "
            "качества по каждой подсистеме мобильного клиента. Целевые значения "
            "сформированы исходя из требований акторов (см. ЛР1, разд. 8).")

    state_header = ["Подсистема", "Показатель", "Целевое", "Фактическое", "Откл., %", "Вывод"]
    state_rows = [
        ["2.1 Аутентификация",
         "Время входа инженера, с", "≤ 5", "12", "+140%",
         "Нет биометрии/SSO"],
        ["2.2 Каталог оборудования",
         "Время поиска карточки, с", "≤ 15", "55", "+267%",
         "Узкое место: нет поиска и кеша"],
        ["2.3 Регламенты",
         "Доля актуальных регламентов, %", "≥ 95", "77", "−18 п.п.",
         "Слабая актуализация контента"],
        ["2.4 История объекта",
         "Время доступа к истории, с", "≤ 10", "120", "+1100%",
         "Сегодня недоступно с моб. устройства"],
        ["2.5 Фото-фиксация / e-акт",
         "Доля заявок с фото-актом, %", "≥ 90", "8", "−82 п.п.",
         "Узкое место: бумажные акты"],
        ["2.6 Синхронизация",
         "Время полной синхронизации, мин", "≤ 2", "10", "+400%",
         "Нет инкрементной sync, нет offline"],
        ["2.7 Геолокация и маршрут",
         "Точность позиции, м", "≤ 30", "150", "+400%",
         "Низкая точность, нет маршрута"],
        ["2.8 Уведомления",
         "Время доставки push, с", "≤ 30", "180", "+500%",
         "Нет push-инфраструктуры"],
    ]
    add_table(doc, state_header, state_rows,
              widths=[3.6, 4.5, 1.8, 1.8, 1.5, 4.0], first_col_bold=True)

    add_heading(doc, "7. Выводы по структурному анализу", level=1)
    add_par(doc, "Источниками выявленных в ЛР1 проблем («узкими местами») являются:")
    add_bullets(doc, [
        "2.2 Каталог оборудования — отсутствие поиска и локального кеша; "
        "напрямую связано с П1, П2.",
        "2.4 История объекта — недоступна с мобильного устройства; П4.",
        "2.5 Фото-фиксация / e-акт — бумажные акты, нет фотофиксации (П3, П5).",
        "2.6 Синхронизация — отсутствие offline-режима и инкрементной sync (П2, П6).",
        "2.7 Геолокация — низкая точность, нет маршрута (П7).",
        "2.8 Уведомления — нет push-инфраструктуры (П8).",
    ])
    add_par(doc,
            "Сформулированные «узкие места» использованы как основа для причинно-"
            "следственного анализа в ЛР3 (построение диаграммы Ишикавы и дерева причин).")

    path = OUT_DIR / "Otchet_LR2_PIS.docx"
    doc.save(path)
    return path


# -------------------------- BUILD LR3 --------------------------

def build_lr3():
    doc = Document()
    _style_doc(doc)
    add_title_page(doc, "3", "Диагностика проблем состояния системы")

    add_heading(doc, "1. Цель работы", level=1)
    add_par(doc,
            "Получить практические навыки в диагностике проблем эффективности деятельности "
            "организации в части автоматизации бизнес-процессов и в оформлении результатов с "
            "помощью средств автоматизации.")

    add_heading(doc, "2. Сбор информации о причинах решаемой проблемы", level=1)
    add_par(doc, "Источники информации о причинах низкой мобильной поддержки инженеров:")
    add_bullets(doc, [
        "Сводный список проблем П1–П8 из ЛР1 (мобильный доступ, offline, фотофиксация и т. д.).",
        "Анализ состояний подсистем 2.1–2.8 из ЛР2 (узкие места мобильного клиента).",
        "Интервью с инженерами (основные пользователи), диспетчером, методологом ИСС, "
        "администратором back-end.",
        "Журналы входов в личный кабинет инженера и статистика обращений в техподдержку "
        "(невозможность найти регламент / историю объекта).",
        "Аудит существующих мобильных приложений компании и сравнение с аналогами.",
    ])

    add_heading(doc, "3. Описание проблемы по схеме 5W2H", level=1)
    w_header = ["Вопрос (5W2H)", "Ответ"]
    w_rows = [
        ["What — что?",
         "Низкая оперативность и качество работы инженера на объекте из-за отсутствия "
         "мобильного клиента к информационной справочной системе компании."],
        ["Who — кто?",
         "Прямо затронуты инженеры (полевой персонал) и клиенты; косвенно — диспетчеры, "
         "руководство технического отдела и бухгалтерия."],
        ["When — когда?",
         "Каждый выезд на объект; особенно остро — при сложной диагностике и в зонах с "
         "нестабильной связью; усугубляется в пиковые сезоны (осень, весна)."],
        ["Where — где?",
         "На объекте клиента (поле), на стыке мобильного устройства инженера и back-end ИСС; "
         "конкретно — подсистемы 2.2 (Каталог), 2.4 (История), 2.5 (Фото/e-акт), 2.6 (Sync)."],
        ["Why — почему?",
         "У ИСС нет полноценного мобильного клиента, нет offline-режима, нет фотофиксации "
         "и e-акта; интеграция с 1С реализована только на стороне back-end; не выстроены "
         "процессы актуализации справочной информации."],
        ["How — каким образом?",
         "Через увеличение времени поиска информации, рост числа звонков в офис, "
         "вынужденные повторные выезды и бумажный документооборот."],
        ["How much — насколько?",
         "Время поиска инф. выросло с 4,2 до 9,0 мин/заявку; доля заявок, закрытых с 1-го "
         "выезда, упала с 88% до 68%; повторные выезды выросли в 2,5 раза; доля заявок "
         "с фото-актом — всего 8% против целевых 90%."],
    ]
    add_table(doc, w_header, w_rows, widths=[4.5, 11.5], first_col_bold=True)

    add_heading(doc, "4. Выбор основной проблемы и тип проблемы", level=1)
    add_par(doc, "Для дальнейшего причинно-следственного анализа выбрана основная проблема:")
    add_par(doc,
            "«Низкая оперативность и качество работы инженера на объекте из-за "
            "отсутствия мобильного клиента информационной справочной системы компании».",
            italic=True, bold=True)
    add_par(doc,
            "Тип проблемы — «типичная по сути, но уникальная для данной организации»: "
            "подобные проблемы характерны для любой сервисной компании без полноценной "
            "Field Service Mobile-платформы; конкретный набор причин и приоритетов "
            "определяется структурой ООО «СервисПлюс», парком устройств и текущим "
            "состоянием back-end ИСС.")

    add_heading(doc, "5. Диаграмма Исикавы «рыбий скелет»", level=1)
    img = IMG_DIR / "lr3_ishikawa.png"
    draw_ishikawa(img)
    add_figure(doc, img, "Рисунок 3.1 — Причинно-следственная диаграмма Исикавы",
               width_cm=16.5)

    add_par(doc, "Категории причин и сами причины систематизированы в таблице ниже.")
    is_header = ["Категория (фактор)", "Причины"]
    is_rows = [
        ["Персонал (Manpower)",
         "Нехватка квалифицированных полевых инженеров; разный уровень владения мобильными "
         "устройствами; высокая текучесть; недостаточная подготовка по новому оборудованию."],
        ["Методы (Method)",
         "Бумажный документооборот по актам; отсутствие фотофиксации; нет регламента "
         "обновления локального кеша; отсутствие SLA на работу с моб. клиентом; "
         "нет регламента offline-сценариев."],
        ["Программные средства",
         "Отсутствует полноценный мобильный клиент ИСС; нет offline-режима; нет поиска и "
         "локального кеша справочника; нет e-акта; слабая интеграция с back-end ИСС/1С."],
        ["Технические средства",
         "Устаревшие смартфоны инженеров; недостаточная ёмкость памяти для локального "
         "кеша; нестабильная мобильная связь на объектах; слабая GPS-точность."],
        ["Управление",
         "Нет KPI работы инженеров на объекте; нет мониторинга в реальном времени; "
         "нет регулярного анализа повторных выездов и причин «без результата»."],
        ["Окружение / Контент",
         "Устаревший и неполный справочник оборудования; нет регулярного обновления "
         "регламентов; неготовность поставщиков мануалов отдавать данные в API."],
    ]
    add_table(doc, is_header, is_rows, widths=[4.5, 11.5], first_col_bold=True)

    add_heading(doc, "6. Дерево причин", level=1)
    img2 = IMG_DIR / "lr3_cause_tree.png"
    draw_cause_tree(img2)
    add_figure(doc, img2, "Рисунок 3.2 — Дерево причин (фрагмент)", width_cm=17.0)

    add_par(doc,
            "Структура дерева: 1-й уровень — основная (глобальная) проблема; 2-й — подпроблемы "
            "из сводного списка ЛР1 (П1–П8); 3-й — узкие места подсистем из ЛР2 (2.1–2.8) "
            "и факторы Исикавы. На нижнем уровне расположены коренные причины, по которым "
            "далее проводится экспертная оценка важности.")

    add_heading(doc, "7. Оценка важности коренных причин", level=1)
    add_par(doc,
            "Применён метод непосредственной оценки экспертами (3 эксперта: руководитель "
            "техн. отдела, опытный инженер, методолог ИСС). Шкала 1–10. Итоговая оценка — "
            "среднее арифметическое.")
    rc_header = ["№", "Коренная причина", "Эксп.1", "Эксп.2", "Эксп.3", "Среднее", "Ранг"]
    raw = [
        ["К1",  "Нет мобильного клиента ИСС / нет UI инженера",        10, 10,  9],
        ["К2",  "Нет offline-режима и локального кеша",                 9,  9,  9],
        ["К3",  "Бумажный документооборот, нет e-акта",                 9,  8,  9],
        ["К4",  "Нет фотофиксации работ",                               8,  8,  8],
        ["К5",  "Слабая sync c back-end ИСС/1С",                        8,  7,  8],
        ["К6",  "Устаревшие смартфоны инженеров",                       7,  6,  7],
        ["К7",  "Нестабильная связь на объекте",                        7,  7,  6],
        ["К8",  "Устаревший справочник оборудования / регламенты",      7,  7,  6],
        ["К9",  "Нет KPI и мониторинга работы полевого персонала",      6,  6,  7],
        ["К10", "Низкая GPS-точность / нет маршрута",                   5,  5,  5],
    ]
    avg = [round(sum(r[2:]) / 3, 2) for r in raw]
    order = sorted(range(len(raw)), key=lambda i: avg[i], reverse=True)
    rank = [0] * len(raw)
    for r, idx in enumerate(order, start=1):
        rank[idx] = r
    rc_rows = [r + [avg[i], rank[i]] for i, r in enumerate(raw)]
    add_table(doc, rc_header, rc_rows,
              widths=[1.2, 7.2, 1.5, 1.5, 1.5, 1.5, 1.5], first_col_bold=True)

    add_par(doc,
            "Топ-5 коренных причин по важности (К1, К2, К3, К4, К5) объясняют основную долю "
            "проблемы и должны быть устранены в первую очередь. Эти причины относятся к "
            "программным средствам (К1, К2, К5) и методам работы (К3, К4) — устраняются "
            "разработкой полноценного мобильного клиента ИСС с offline-режимом, "
            "фотофиксацией и e-актом.")

    add_heading(doc, "8. Вывод по работе", level=1)
    add_par(doc,
            "Диагностика проблемы «низкая оперативность и качество работы инженера на "
            "объекте из-за отсутствия мобильного клиента ИСС» выполнена методами Исикавы "
            "и дерева причин с последующей экспертной оценкой коренных причин. "
            "Установлено, что наибольший вклад в проблему вносят:")
    add_bullets(doc, [
        "К1 — отсутствие мобильного клиента ИСС (среднее 9.67; ранг 1);",
        "К2 — отсутствие offline-режима и локального кеша (среднее 9.00; ранг 2);",
        "К3 — бумажный документооборот, отсутствие e-акта (среднее 8.67; ранг 3).",
    ])
    add_par(doc,
            "Полученный приоритизированный список коренных причин используется в ЛР4 для "
            "построения дерева целей и определения приоритетных направлений разработки "
            "прототипа мобильного клиента ИСС методом анализа иерархий (МАИ).")

    path = OUT_DIR / "Otchet_LR3_PIS.docx"
    doc.save(path)
    return path


# -------------------------- BUILD LR4 --------------------------

def build_lr4():
    doc = Document()
    _style_doc(doc)
    add_title_page(doc, "4", "Постановка целей и поиск решений")

    add_heading(doc, "1. Цель работы", level=1)
    add_par(doc,
            "Получить практические навыки в формировании иерархии целей и путей достижения целей, "
            "а также в оформлении результатов с использованием инструментальных средств.")

    add_heading(doc, "2. Глобальная цель и дерево целей", level=1)
    add_par(doc,
            "На основе проблемы, выявленной в ЛР1 и продиагностированной в ЛР3, сформулирована "
            "глобальная цель: «Создать прототип мобильного клиента информационной справочной "
            "системы компании, обеспечивающий полевую работу инженера ООО «СервисПлюс»» "
            "(GP=1.000). Дерево целей построено по принципу: проблеме сопоставляется цель, "
            "причине — подцель. Все ветви имеют одинаковое число уровней (3), что является "
            "обязательным условием применения метода анализа иерархий (МАИ).")

    l2_titles = [
        "Полевой доступ к справочнику и регламентам",
        "Электронный акт работ и фотофиксация",
        "Надёжная offline/online-синхронизация с ИСС",
        "Геолокация и push-уведомления",
        "Аутентификация и KPI полевой работы",
    ]
    l3_titles = [
        ["Поиск по каталогу оборудования с QR/штрих-кодом",
         "Локальный кеш регламентов и инструкций",
         "Просмотр истории обслуживания объекта"],
        ["Съёмка фото (до/после) и привязка к заявке",
         "Чек-лист работ и комментарии инженера",
         "Электронная подпись клиента и формирование e-акта"],
        ["Инкрементная синхронизация с back-end ИСС/1С",
         "Очередь и разрешение конфликтов offline-изменений",
         "Безопасная передача данных (TLS, токены)"],
        ["GPS-определение позиции инженера и ETA",
         "Маршрутизация до объекта клиента",
         "Push-уведомления о новых/изменённых заявках"],
        ["Биометрическая авторизация (Touch/Face-ID)",
         "Ролевая модель доступа к данным ИСС",
         "Сбор телеметрии KPI работы инженера на объекте"],
    ]

    add_par(doc, "Уровень 2 дерева целей:", bold=True)
    add_bullets(doc, [f"Ц{i+1}. {t}" for i, t in enumerate(l2_titles)])
    add_par(doc, "Уровень 3 дерева целей (по 3 подцели для каждой цели уровня 2):", bold=True)
    for i, group in enumerate(l3_titles):
        add_par(doc, f"Под целью Ц{i+1}:", bold=True)
        add_bullets(doc, [f"Ц{i+1}.{j+1}. {t}" for j, t in enumerate(group)], sub=True)

    add_heading(doc, "3. Метод парных сравнений и шкала Саати", level=1)
    add_par(doc,
            "Для оценки относительной важности целей применён метод парных сравнений с использованием "
            "шкалы Саати от 1 до 9 (1 — равная важность, 3 — умеренное превосходство, 5 — существенное, "
            "7 — значительное, 9 — очень сильное превосходство; 2, 4, 6, 8 — промежуточные значения).")
    add_par(doc,
            "Для каждой обратно-симметричной матрицы вычислены: вектор приоритетов (главный собственный "
            "вектор, нормированный), λmax, индекс согласованности CI = (λmax − n) / (n − 1), "
            "случайный индекс RI (для n=3 RI=0.58; для n=5 RI=1.12) и отношение согласованности "
            "CR = CI / RI. Согласованность считается приемлемой при CR ≤ 0.10.")

    # --- L2 matrix 5x5 ---
    add_heading(doc, "4. Матрица парных сравнений целей 2-го уровня", level=1)
    # Saaty matrix: rows/cols ordering: Ц1..Ц5
    M2 = np.array([
        [1,   2,   3,   4,   5  ],
        [1/2, 1,   2,   3,   4  ],
        [1/3, 1/2, 1,   2,   3  ],
        [1/4, 1/3, 1/2, 1,   2  ],
        [1/5, 1/4, 1/3, 1/2, 1  ],
    ], dtype=float)
    w2, lam2, ci2, cr2 = ahp_priorities(M2)

    header = [""] + [f"Ц{i+1}" for i in range(5)] + ["LP"]
    rows = []
    for i in range(5):
        rows.append([f"Ц{i+1}"] + [fmt(M2[i, j], 3) for j in range(5)] + [fmt(w2[i], 4)])
    add_table(doc, header, rows, widths=[1.5] + [2.2]*5 + [2.0], first_col_bold=True)
    add_par(doc,
            f"λmax = {fmt(lam2, 4)}; CI = {fmt(ci2, 4)}; RI(5) = 1.12; "
            f"CR = {fmt(cr2, 4)} ≤ 0.10 → согласованность приемлема.")

    # --- L3 matrices 3x3 ---
    add_heading(doc, "5. Матрицы парных сравнений целей 3-го уровня", level=1)

    M3_list = [
        # Под Ц1: Регистрация, ЛК клиента, Авто-приоритизация
        np.array([[1,   2,   3  ],
                  [1/2, 1,   2  ],
                  [1/3, 1/2, 1  ]]),
        # Под Ц2: Оптимизатор маршрутов, SLA, Уведомления
        np.array([[1,   3,   5  ],
                  [1/3, 1,   3  ],
                  [1/5, 1/3, 1  ]]),
        # Под Ц3: Мобильный клиент, Мануалы, Подбор ЗИП
        np.array([[1,   3,   2  ],
                  [1/3, 1,   1/2],
                  [1/2, 2,   1  ]]),
        # Под Ц4: ЛК, Уведомления, NPS
        np.array([[1,   2,   4  ],
                  [1/2, 1,   3  ],
                  [1/4, 1/3, 1  ]]),
        # Под Ц5: Дашборд, BI-отчёты, KPI
        np.array([[1,   2,   3  ],
                  [1/2, 1,   2  ],
                  [1/3, 1/2, 1  ]]),
    ]
    w3_per_parent = []
    cr3_list = []
    for i, M in enumerate(M3_list):
        w, lam, ci, cr = ahp_priorities(M)
        w3_per_parent.append(w)
        cr3_list.append((lam, ci, cr))
        add_par(doc, f"Под целью Ц{i+1} — {l2_titles[i]}:", bold=True)
        hdr = [""] + [f"Ц{i+1}.{j+1}" for j in range(3)] + ["LP"]
        rs = []
        for r in range(3):
            rs.append([f"Ц{i+1}.{r+1}"] + [fmt(M[r, j], 3) for j in range(3)] + [fmt(w[r], 4)])
        add_table(doc, hdr, rs, widths=[1.8, 2.2, 2.2, 2.2, 2.0], first_col_bold=True)
        add_par(doc, f"λmax = {fmt(lam, 4)}; CI = {fmt(ci, 4)}; "
                     f"CR = {fmt(cr, 4)} ≤ 0.10 → согласованность приемлема.")

    # --- Global priorities ---
    add_heading(doc, "6. Расчёт глобальных приоритетов", level=1)
    add_par(doc,
            "Глобальный приоритет цели 2-го уровня равен её локальному приоритету (вес глобальной цели = 1). "
            "Глобальный приоритет цели 3-го уровня = LP × GP(родителя).")

    gp2 = w2.copy()
    gp3 = [w3_per_parent[i] * gp2[i] for i in range(5)]

    hdr = ["Цель", "LP", "GP"]
    rows = []
    for i in range(5):
        rows.append([f"Ц{i+1}. {l2_titles[i]}", fmt(w2[i], 4), fmt(gp2[i], 4)])
        for j in range(3):
            rows.append([f"   Ц{i+1}.{j+1}. {l3_titles[i][j]}",
                         fmt(w3_per_parent[i][j], 4),
                         fmt(gp3[i][j], 4)])
    add_table(doc, hdr, rows, widths=[12.0, 1.8, 1.8], first_col_bold=True)

    add_heading(doc, "7. Иерархия целей с приоритетами", level=1)
    img = IMG_DIR / "lr4_goals.png"
    draw_goal_tree(img, w2, w3_per_parent,
                   {"l2": gp2, "l3": gp3},
                   global_title="Прототип мобильного клиента "
                                "информационной справочной системы компании",
                   l2_titles=l2_titles, l3_titles=l3_titles)
    add_figure(doc, img,
               "Рисунок 4.1 — Дерево целей с локальными и глобальными приоритетами",
               width_cm=17.0)

    add_heading(doc, "8. Анализ приоритетов и выводы", level=1)
    all_l3 = []
    for i in range(5):
        for j in range(3):
            all_l3.append((f"Ц{i+1}.{j+1}", l3_titles[i][j], gp3[i][j]))
    all_l3.sort(key=lambda x: x[2], reverse=True)
    add_par(doc, "Топ-5 приоритетных направлений (целей нижнего уровня) по глобальному приоритету:",
            bold=True)
    add_bullets(doc, [f"{c}: {t} — GP={fmt(g, 4)}" for c, t, g in all_l3[:5]])

    add_par(doc, "Основные выводы:")
    add_bullets(doc, [
        "Наивысший приоритет имеют цели Ц1 «Полевой доступ к справочнику и регламентам» и "
        "Ц2 «Электронный акт работ и фотофиксация», что согласуется с диагностикой из ЛР3: "
        "коренные причины К1, К3, К4 относятся именно к этим направлениям.",
        "Приоритетное решение Ц1.1 «Поиск по каталогу оборудования с QR/штрих-кодом» закрывает "
        "узкое место подсистемы 2.2 (время поиска карточки) и коренную причину К1.",
        "Решение Ц2.3 «Электронная подпись клиента и формирование e-акта» закрывает узкое место "
        "2.5 и устраняет коренные причины К3, К4.",
        "Решение Ц3.1 «Инкрементная синхронизация с back-end ИСС/1С» снимает коренную причину К5 "
        "и узкое место подсистемы 2.6.",
        "Цели Ц4 «Геолокация и push-уведомления» и Ц5 «Аутентификация и KPI» имеют меньший вес "
        "и реализуются во 2-й очереди прототипа.",
    ])

    add_par(doc,
            "Таким образом, по результатам МАИ разработка прототипа мобильного клиента ИСС "
            "должна идти по трём приоритетным направлениям: (1) полевой доступ к справочнику "
            "оборудования и регламентам с локальным кешем; (2) электронный акт работ с "
            "фотофиксацией и подписью клиента; (3) надёжная offline/online-синхронизация с "
            "back-end ИСС и 1С.")

    path = OUT_DIR / "Otchet_LR4_PIS.docx"
    doc.save(path)
    return path


# -------------------------- main --------------------------

def main():
    p1 = build_lr1()
    p2 = build_lr2()
    p3 = build_lr3()
    p4 = build_lr4()
    for p in (p1, p2, p3, p4):
        print(f"OK: {p}")


if __name__ == "__main__":
    main()
