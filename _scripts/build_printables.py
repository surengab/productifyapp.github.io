#!/usr/bin/env python3
"""Rebuild the printable PDFs: python3 _scripts/build_printables.py.

Builds the monthly and weekly habit trackers, the 30-day trackers and the
year-in-pixels sheet and the wheel of life, in A4 and US Letter, then the dated edition for
DATED_YEAR (12 dated monthly sheets and a dated year in pixels), then the
localized editions (printables_l10n.py). Each October, bump DATED_YEAR and
update the two guide pages that link the dated files. Each PDF footer links back to the
page that offers it. Requires reportlab and pypdf for authoring only; the
deployed site is static.
"""
import calendar
import math
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter, landscape
from reportlab.pdfgen import canvas
from pypdf import PdfReader
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'assets' / 'printables'
INK = colors.HexColor('#202536')
MUTED = colors.HexColor('#535B6B')
LINE = colors.HexColor('#A4ACB9')
PALE = colors.HexColor('#F1F3F8')
BLUE = colors.HexColor('#4059BE')
DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
# Localized sheets swap these for an embedded CJK font where needed (printables_l10n.py).
FONTS = {'regular': 'Helvetica', 'bold': 'Helvetica-Bold'}


def text(c, x, y, value, size=10, bold=False, color=INK):
    c.setFillColor(color)
    c.setFont(FONTS['bold'] if bold else FONTS['regular'], size)
    c.drawString(x, y, value)


def rule(c, x, y, width):
    c.setStrokeColor(LINE)
    c.setLineWidth(0.5)
    c.line(x, y, x + width, y)


PRINTABLE_PATH = '/guides/habit-tracker-printable/'
THIRTY_DAY_PATH = '/guides/30-day-habit-tracker/'
PIXELS_PATH = '/guides/year-in-pixels/'
DRY_PATH = '/guides/dry-january-tracker/'
WHEEL_PATH = '/guides/wheel-of-life/'
MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
MONTH_LENGTHS = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
DATED_YEAR = 2027
MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
               'November', 'December']
WEEKDAY_LETTERS = ['M', 'T', 'W', 'T', 'F', 'S', 'S']  # indexed by calendar.weekday(): Monday = 0
WEEKEND = colors.HexColor('#F7F8FB')
WEEKEND_HEAD = colors.HexColor('#E3E7F0')


# Bottom-right QR to the App Store, tagged per sheet and language (App Store Connect campaigns).
QR = 68  # about 2.4 cm, so it scans from a home print
APP_CT = {'habit-tracker-printable': 'printable', '30-day-habit-tracker': '30day', 'year-in-pixels': 'pixels',
          'dry-january-tracker': 'dryjan', 'wheel-of-life': 'wheel'}


def app_qr(c, width, path, size_label, line):
    parts = path.strip('/').split('/')
    ct = 'pdf-' + APP_CT[parts[-1]] + ('' if parts[0] == 'guides' else '-' + parts[0])
    qr = QrCodeWidget(f'https://apps.apple.com/app/id1389900237?pt=119082781&ct={ct}&mt=8', barBorder=2)
    x0, y0, x1, y1 = qr.getBounds()
    d = Drawing(QR, QR, transform=[QR / (x1 - x0), 0, 0, QR / (y1 - y0), 0, 0])
    d.add(qr)
    x = width - 36 - QR
    renderPDF.draw(d, c, x, 14)
    c.setFillColor(INK)
    c.setFont(FONTS['bold'], 9)
    c.drawRightString(x - 8, 27, line)  # same baseline as the site link on the left
    # Paper size goes under the site link on the left, away from the app line.
    c.setFillColor(MUTED)
    c.setFont(FONTS['regular'], 7)
    c.drawString(36, 15, size_label)


def header(c, width, height, title, subtitle, size_label, path=PRINTABLE_PATH,
           app_line='Scan for a free daily reminder to fill this in'):
    text(c, 36, height - 35, 'PRODUCTIFY  /  MAKE ROOM FOR ONE HABIT', 9, True, BLUE)
    text(c, 36, height - 72, title, 29, True)
    text(c, 36, height - 94, subtitle, 10, color=MUTED)
    app_qr(c, width, path, size_label, app_line)
    label = 'productifyapp.org' + path
    text(c, 36, 27, label, 8, color=MUTED)
    link_width = c.stringWidth(label, FONTS['regular'], 8)
    c.linkURL('https://productifyapp.org' + path, (36, 23, 36 + link_width, 37), relative=0)


def grid(c, top, widths, labels, rows, row_height, header_height):
    left, total = 36, sum(widths)
    bottom = top - header_height - rows * row_height
    c.setFillColor(PALE)
    c.rect(left, top - header_height, total, header_height, stroke=0, fill=1)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.5)
    c.rect(left, bottom, total, top - bottom, stroke=1, fill=0)
    x = left
    for i, cell_width in enumerate(widths):
        if i:
            c.line(x, bottom, x, top)
        if i == 0:
            text(c, x + 10, top - header_height / 2 - 3, labels[i], 10, True)
        else:
            c.setFont(FONTS['bold'], 8 if len(labels) > 8 else 10)
            c.setFillColor(INK)
            c.drawCentredString(x + cell_width / 2, top - header_height / 2 - 3, labels[i])
        x += cell_width
    for n in range(rows):
        y = top - header_height - n * row_height
        c.line(left, y, left + total, y)
    return bottom


def monthly(c, width, height, size_label):
    header(c, width, height, 'Monthly habit tracker', 'One mark per day. A small routine is enough.', size_label + ' / landscape')
    text(c, 36, height - 126, 'MONTH / YEAR', 8, True, MUTED)
    rule(c, 120, height - 129, 180)
    text(c, 338, height - 126, 'MY FOCUS THIS MONTH', 8, True, MUTED)
    rule(c, 469, height - 129, width - 505)
    available = width - 72
    widths = [160] + [(available - 160) / 31] * 31
    bottom = grid(c, height - 150, widths, ['HABIT + TARGET'] + [str(day) for day in range(1, 32)], 8, 29, 27)
    text(c, 36, bottom - 20, 'KEY  Tick = completed    Dash = not scheduled    Blank = missed or not logged', 9, color=MUTED)
    text(c, 36, bottom - 36, 'Cross out dates that are not in this month. Decide the schedule before tracking.', 9, color=MUTED)
    text(c, 36, bottom - 65, 'WHAT WORKED?', 8, True)
    text(c, width / 2 + 12, bottom - 65, 'ONE CHANGE FOR NEXT MONTH', 8, True)
    rule(c, 36, bottom - 87, width / 2 - 60)
    rule(c, width / 2 + 12, bottom - 87, width / 2 - 48)


def weekly(c, width, height, size_label, start):
    days = DAYS if start == 'monday' else DAYS[-1:] + DAYS[:-1]
    header(c, width, height, 'Weekly habit tracker', f'{start.title()} start. Choose when each habit is due before you begin.', size_label + ' / portrait')
    text(c, 36, height - 132, 'WEEK OF', 8, True, MUTED)
    rule(c, 92, height - 135, 160)
    text(c, 36, height - 159, 'MY FIRST HABIT', 8, True, MUTED)
    rule(c, 132, height - 162, width - 168)
    available = width - 72
    widths = [176] + [(available - 176) / 7] * 7
    bottom = grid(c, height - 185, widths, ['HABIT + TARGET'] + days, 5, 55, 32)
    text(c, 36, bottom - 24, 'KEY  Tick = completed    Dash = not scheduled', 9, color=MUTED)
    text(c, 36, bottom - 40, 'Blank = missed or not logged. You can also write an amount, such as minutes.', 9, color=MUTED)
    text(c, 36, bottom - 73, 'REVIEW THE PLANNED DAYS', 9, True)
    text(c, 36, bottom - 91, 'What fitted your week? What got in the way?', 10, color=MUTED)
    rule(c, 36, bottom - 115, width - 72)
    text(c, 36, bottom - 143, 'ONE SMALL CHANGE FOR NEXT WEEK', 9, True)
    rule(c, 36, bottom - 170, width - 72)


def centred(c, x, y, value, size=10, bold=False, color=INK):
    c.setFillColor(color)
    c.setFont(FONTS['bold'] if bold else FONTS['regular'], size)
    c.drawCentredString(x, y, value)


def thirty_day_single(c, width, height, size_label):
    """One habit, thirty days, laid out as weeks so the check-ins line up."""
    header(c, width, height, '30-day habit tracker', 'One habit for thirty days. Tick each day you do it; the weekly check-ins keep it realistic.',
           size_label + ' / portrait', THIRTY_DAY_PATH)
    fields = [('MY HABIT', height - 132), ('DAILY TARGET', height - 158), ('WHY IT MATTERS TO ME', height - 184)]
    for label, y in fields:
        text(c, 36, y, label, 8, True, MUTED)
        rule(c, 160, y - 3, width - 196)
    text(c, 36, height - 210, 'START DATE', 8, True, MUTED)
    rule(c, 160, height - 213, 120)
    text(c, 300, height - 210, 'END DATE', 8, True, MUTED)
    rule(c, 360, height - 213, width - 396)

    left, top = 36, height - 236
    label_w, review_w = 58, 92
    cell = (width - 72 - label_w - review_w) / 7
    row_h = min(cell, 66)
    c.setFillColor(PALE)
    c.rect(left, top - 22, width - 72, 22, stroke=0, fill=1)
    text(c, left + 8, top - 15, 'WEEK', 8, True)
    text(c, left + label_w + cell * 7 + 8, top - 15, 'CHECK-IN', 8, True)
    y = top - 22
    c.setStrokeColor(LINE)
    c.setLineWidth(0.5)
    for week in range(5):
        days = range(week * 7 + 1, min(week * 7 + 8, 31))
        c.setStrokeColor(LINE)
        c.rect(left, y - row_h, width - 72, row_h, stroke=1, fill=0)
        text(c, left + 8, y - row_h / 2 - 3, f'Week {week + 1}', 9, True)
        for i in range(7):
            x = left + label_w + cell * i
            c.line(x, y - row_h, x, y)
            day = week * 7 + i + 1
            if day <= 30:
                text(c, x + 5, y - 12, str(day), 8, True, MUTED)
            else:
                c.setFillColor(PALE)
                c.rect(x + 0.5, y - row_h + 0.5, cell - 1, row_h - 1, stroke=0, fill=1)
        c.line(left + label_w + cell * 7, y - row_h, left + label_w + cell * 7, y)
        prompt = 'Day 30: keep, adjust or stop?' if week == 4 else 'Easier or harder?'
        c.setFillColor(MUTED)
        c.setFont(FONTS['regular'], 7)
        c.drawString(left + label_w + cell * 7 + 6, y - 12, prompt if week < 4 else 'Day 30 review:')
        y -= row_h
    bottom = y
    text(c, 36, bottom - 22, 'KEY  Tick = done    Dash = planned rest day    Blank = missed or not logged', 9, color=MUTED)
    text(c, 36, bottom - 38, 'A missed day is information, not a reset. Pick up again the next day.', 9, color=MUTED)
    text(c, 36, bottom - 70, 'DAYS DONE', 8, True)
    rule(c, 100, bottom - 73, 50)
    text(c, 156, bottom - 70, '/ 30', 9, color=MUTED)
    text(c, 220, bottom - 70, 'WHAT MADE IT EASIER?', 8, True)
    rule(c, 340, bottom - 73, width - 376)
    text(c, 36, bottom - 100, 'WHAT I WILL KEEP OR CHANGE AFTER DAY 30', 8, True)
    rule(c, 36, bottom - 124, width - 72)


def dry_month(c, width, height, size_label):
    """Dry January: 31 alcohol-free days in weekly rows, with a weekly check-in and money saved."""
    header(c, width, height, 'Dry January tracker', 'Thirty-one alcohol-free days. Tick each one and check in at the end of every week.',
           size_label + ' / portrait', DRY_PATH)
    fields = [('MY REASON', height - 132), ("WHAT I'LL DRINK INSTEAD", height - 158), ("WHO I'VE TOLD", height - 184)]
    for label, y in fields:
        text(c, 36, y, label, 8, True, MUTED)
        rule(c, 160, y - 3, width - 196)
    text(c, 36, height - 210, 'MY RULES', 8, True, MUTED)
    rule(c, 160, height - 213, width - 196)

    left, top = 36, height - 236
    label_w, review_w = 58, 92
    cell = (width - 72 - label_w - review_w) / 7
    row_h = min(cell, 66)
    c.setFillColor(PALE)
    c.rect(left, top - 22, width - 72, 22, stroke=0, fill=1)
    text(c, left + 8, top - 15, 'WEEK', 8, True)
    text(c, left + label_w + cell * 7 + 8, top - 15, 'CHECK-IN', 8, True)
    prompts = ['What was hardest?', 'What helped?', 'Sleep and energy?', 'What will I keep?', 'Day 31 review:']
    y = top - 22
    c.setLineWidth(0.5)
    for week in range(5):
        c.setStrokeColor(LINE)
        c.rect(left, y - row_h, width - 72, row_h, stroke=1, fill=0)
        text(c, left + 8, y - row_h / 2 - 3, f'Week {week + 1}', 9, True)
        for i in range(7):
            x = left + label_w + cell * i
            c.line(x, y - row_h, x, y)
            day = week * 7 + i + 1
            if day <= 31:
                text(c, x + 5, y - 12, str(day), 8, True, MUTED)
            else:
                c.setFillColor(PALE)
                c.rect(x + 0.5, y - row_h + 0.5, cell - 1, row_h - 1, stroke=0, fill=1)
        c.line(left + label_w + cell * 7, y - row_h, left + label_w + cell * 7, y)
        c.setFillColor(MUTED)
        c.setFont(FONTS['regular'], 7)
        c.drawString(left + label_w + cell * 7 + 6, y - 12, prompts[week])
        y -= row_h
    bottom = y
    text(c, 36, bottom - 22, 'KEY  Tick = alcohol-free day    Circle = a slip (note what happened)    Blank = not logged', 9, color=MUTED)
    text(c, 36, bottom - 38, 'A slip is information, not a restart. Note the trigger and carry on the next day.', 9, color=MUTED)
    text(c, 36, bottom - 70, 'ALCOHOL-FREE DAYS', 8, True)
    rule(c, 136, bottom - 73, 40)
    text(c, 182, bottom - 70, '/ 31', 9, color=MUTED)
    text(c, 240, bottom - 70, 'MONEY SAVED', 8, True)
    rule(c, 312, bottom - 73, width - 348)
    text(c, 36, bottom - 100, 'WHAT I WILL KEEP AFTER JANUARY', 8, True)
    rule(c, 36, bottom - 124, width - 72)


def thirty_day_multi(c, width, height, size_label):
    """Several habits across 30 numbered days, with a total column."""
    header(c, width, height, '30-day habit tracker', 'Up to eight habits across thirty days. Start on any date and total each row at the end.',
           size_label + ' / landscape', THIRTY_DAY_PATH)
    text(c, 36, height - 126, 'START DATE', 8, True, MUTED)
    rule(c, 104, height - 129, 150)
    text(c, 290, height - 126, 'MY FOCUS FOR THESE 30 DAYS', 8, True, MUTED)
    rule(c, 446, height - 129, width - 482)
    available = width - 72
    first, total_w = 150, 40
    day_w = (available - first - total_w) / 30
    widths = [first] + [day_w] * 30 + [total_w]
    labels = ['HABIT + TARGET'] + [str(day) for day in range(1, 31)] + ['/30']
    bottom = grid(c, height - 150, widths, labels, 8, 29, 27)
    # Faint week separators after days 7, 14, 21 and 28 make weekly reviews easier to spot.
    c.setStrokeColor(BLUE)
    c.setLineWidth(1)
    for day in (7, 14, 21, 28):
        x = 36 + first + day_w * day
        c.line(x, bottom, x, height - 150)
    c.setLineWidth(0.5)
    text(c, 36, bottom - 20, 'KEY  Tick = completed    Dash = not scheduled    Blank = missed or not logged    Blue lines mark each week', 9, color=MUTED)
    text(c, 36, bottom - 36, 'Write the start date above, then count days from there. The sheet works for any 30 days, not only calendar months.', 9, color=MUTED)
    text(c, 36, bottom - 65, 'WHAT WORKED?', 8, True)
    text(c, width / 2 + 12, bottom - 65, 'ONE CHANGE FOR THE NEXT 30 DAYS', 8, True)
    rule(c, 36, bottom - 87, width / 2 - 60)
    rule(c, width / 2 + 12, bottom - 87, width / 2 - 48)


def year_in_pixels(c, width, height, size_label, year=None):
    """A 12 x 31 grid: one small square per day of the year, colored by a key.

    With a year, the grid is dated: real month lengths and a small weekday letter in each square.
    """
    if year:
        header(c, width, height, f'Year in pixels {year}',
               f'One square for every day of {year}. Choose what to track, pick five colors, fill in a square each evening.',
               size_label + ' / portrait', PIXELS_PATH)
        text(c, 36, height - 124, 'YEAR', 8, True, MUTED)
        text(c, 70, height - 124, str(year), 10, True)
    else:
        header(c, width, height, 'Year in pixels', 'One square for every day of the year. Choose what to track, pick five colors, fill in a square each evening.',
               size_label + ' / portrait', PIXELS_PATH)
        text(c, 36, height - 124, 'YEAR', 8, True, MUTED)
        rule(c, 70, height - 127, 70)
    text(c, 160, height - 124, 'I AM TRACKING', 8, True, MUTED)
    rule(c, 244, height - 127, width - 280)

    legend_h = 118
    top = height - 146
    grid_bottom = 36 + legend_h
    rows = 32  # header + 31 days
    row_h = (top - grid_bottom) / rows
    day_w = 24
    cell_w = min((width - 72 - day_w) / 12, row_h * 1.9)
    grid_w = day_w + cell_w * 12
    left = (width - grid_w) / 2
    c.setFillColor(PALE)
    c.rect(left + day_w, top - row_h, cell_w * 12, row_h, stroke=0, fill=1)
    for m, name in enumerate(MONTHS):
        centred(c, left + day_w + cell_w * m + cell_w / 2, top - row_h + (row_h - 7) / 2 + 1, name, 7, True)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.5)
    for d in range(1, 32):
        y = top - row_h * (d + 1)
        c.setFillColor(MUTED)
        c.setFont(FONTS['bold'], 7)
        c.drawRightString(left + day_w - 6, y + (row_h - 7) / 2 + 1, str(d))
        for m in range(12):
            x = left + day_w + cell_w * m
            length = calendar.monthrange(year, m + 1)[1] if year else MONTH_LENGTHS[m]
            if d > length:
                c.setFillColor(PALE)
                c.rect(x, y, cell_w, row_h, stroke=0, fill=1)
                c.setStrokeColor(LINE)
                c.line(x + 3, y + 3, x + cell_w - 3, y + row_h - 3)
            elif year:
                c.setFillColor(LINE)
                c.setFont(FONTS['regular'], 5)
                c.drawString(x + 2, y + row_h - 6, WEEKDAY_LETTERS[calendar.weekday(year, m + 1, d)])
            elif m == 1 and d == 29:
                c.setFillColor(LINE)
                c.circle(x + cell_w - 4, y + row_h - 4, 1.2, stroke=0, fill=1)
    # Grid lines last, so shaded cells never cover them.
    c.setStrokeColor(LINE)
    c.rect(left + day_w, top - row_h * 32, cell_w * 12, row_h * 32, stroke=1, fill=0)
    for m in range(1, 12):
        x = left + day_w + cell_w * m
        c.line(x, top - row_h * 32, x, top)
    for r in range(1, 32):
        y = top - row_h * r
        c.line(left + day_w, y, left + grid_w, y)

    ly = grid_bottom - 26
    text(c, 36, ly, 'MY COLOR KEY', 8, True)
    text(c, 130, ly, 'Color each square, then write what it means. Mood example: great, good, okay, low, hard.', 8, color=MUTED)
    swatch_w = (width - 72) / 5
    for i in range(5):
        x = 36 + swatch_w * i
        c.setStrokeColor(LINE)
        c.rect(x, ly - 30, 16, 16, stroke=1, fill=0)
        rule(c, x + 22, ly - 28, swatch_w - 34)
    if year:
        text(c, 36, ly - 52, f'Habit example: done, partly done, rest day, missed, not planned. Small letters show the weekday of each date in {year}.', 8, color=MUTED)
    else:
        text(c, 36, ly - 52, 'Habit example: done, partly done, rest day, missed, not planned. A dot marks 29 February for leap years.', 8, color=MUTED)
    text(c, 36, ly - 76, 'WHAT DID THE YEAR SHOW YOU?', 8, True)
    rule(c, 190, ly - 79, width - 238 - QR)


def monthly_dated(c, width, height, size_label, year, month, start):
    """One dated month: weekday letters over every date, shaded weekends and a blue line after each week."""
    days = calendar.monthrange(year, month)[1]
    week_word, end_word = ('Monday', 'Sunday') if start == 'monday' else ('Sunday', 'Saturday')
    header(c, width, height, f'{MONTH_NAMES[month - 1]} {year}',
           f'{year} habit tracker, {week_word}-start weeks. One mark per day; a small routine is enough.',
           size_label + ' / landscape')
    text(c, 36, height - 126, 'MY FOCUS THIS MONTH', 8, True, MUTED)
    rule(c, 152, height - 129, width - 188)

    left, top, first = 36, height - 150, 160
    available = width - 72
    day_w = (available - first) / days
    header_h, rows, row_h = 34, 8, 29
    bottom = top - header_h - rows * row_h
    c.setFillColor(PALE)
    c.rect(left, top - header_h, available, header_h, stroke=0, fill=1)
    text(c, left + 10, top - header_h / 2 - 3, 'HABIT + TARGET', 10, True)
    for d in range(1, days + 1):
        weekday = calendar.weekday(year, month, d)
        x = left + first + day_w * (d - 1)
        if weekday >= 5:
            c.setFillColor(WEEKEND)
            c.rect(x, bottom, day_w, top - header_h - bottom, stroke=0, fill=1)
            c.setFillColor(WEEKEND_HEAD)
            c.rect(x, top - header_h, day_w, header_h, stroke=0, fill=1)
        centred(c, x + day_w / 2, top - 13, WEEKDAY_LETTERS[weekday], 7, color=MUTED)
        centred(c, x + day_w / 2, top - 27, str(d), 8, True)
    # Grid lines after the shading, so shaded cells never cover them.
    c.setStrokeColor(LINE)
    c.setLineWidth(0.5)
    c.rect(left, bottom, available, top - bottom, stroke=1, fill=0)
    for d in range(days):
        x = left + first + day_w * d
        c.line(x, bottom, x, top)
    for r in range(rows):
        y = top - header_h - r * row_h
        c.line(left, y, left + available, y)
    week_end = 6 if start == 'monday' else 5
    c.setStrokeColor(BLUE)
    c.setLineWidth(1)
    for d in range(1, days):
        if calendar.weekday(year, month, d) == week_end:
            x = left + first + day_w * d
            c.line(x, bottom, x, top)
    c.setLineWidth(0.5)

    text(c, 36, bottom - 20, 'KEY  Tick = completed    Dash = not scheduled    Blank = missed or not logged', 9, color=MUTED)
    text(c, 36, bottom - 36, f'Shaded columns are weekends. A blue line closes each {week_word}-start week, after {end_word}.', 9, color=MUTED)
    text(c, 36, bottom - 65, 'WHAT WORKED?', 8, True)
    text(c, width / 2 + 12, bottom - 65, f'ONE CHANGE FOR {year + 1}' if month == 12 else 'ONE CHANGE FOR NEXT MONTH', 8, True)
    rule(c, 36, bottom - 87, width / 2 - 60)
    rule(c, width / 2 + 12, bottom - 87, width / 2 - 48)


# Same 8 areas, in the same order, as /blog/areas-of-life/.
WHEEL_AREAS = [('Health', 'and fitness'), ('Relationships', 'and social life'), ('Career', 'and work'), ('Finances', ''),
               ('Personal growth', 'and learning'), ('Creativity', 'and hobbies'), ('Environment', 'and home'),
               ('Mental and', 'spiritual wellbeing')]


def wheel_of_life(c, width, height, size_label, areas=WHEEL_AREAS):
    """Eight slices with rings 1 to 10, then lines for the one area and habit to work on. areas=None: blank labels."""
    title = 'Wheel of life' if areas else 'Wheel of life (blank)'
    subtitle = ('Score each area from 1 to 10, shade each slice up to its score, then pick one area to lift.' if areas
                else 'Write your own eight areas around the wheel, then score and shade them.')
    header(c, width, height, title, subtitle, size_label + ' / portrait', WHEEL_PATH,
           'Scan for a free daily reminder for your one habit')
    text(c, 36, height - 126, 'DATE', 8, True, MUTED)
    rule(c, 66, height - 129, 150)
    text(c, width / 2 + 12, height - 126, 'NEXT CHECK-IN', 8, True, MUTED)
    rule(c, width / 2 + 82, height - 129, width / 2 - 118)

    r = min(175, (height - 450) / 2)  # as large as the page allows; labels need ~90pt each side
    cx, cy = width / 2, height - 186 - r
    c.setStrokeColor(LINE)
    c.setLineWidth(0.5)
    for ring in range(1, 10):
        c.circle(cx, cy, r * ring / 10, stroke=1, fill=0)
    for i in range(8):
        a = math.radians(90 - 45 * i)
        c.line(cx, cy, cx + r * math.cos(a), cy + r * math.sin(a))
    c.setStrokeColor(INK)
    c.setLineWidth(1)
    c.circle(cx, cy, r, stroke=1, fill=0)
    c.setLineWidth(0.5)
    c.setFillColor(MUTED)
    c.setFont(FONTS['regular'], 6.5)
    for ring in range(1, 11):
        c.drawString(cx + 3, cy + r * ring / 10 - 8, str(ring))

    for i in range(8):
        a = math.radians(67.5 - 45 * i)  # middle of slice i, clockwise from the top
        x, y = cx + (r + 12) * math.cos(a), cy + (r + 12) * math.sin(a)
        right = math.cos(a) > 0
        if not areas:
            y = y if math.sin(a) > 0 else y - 12
            rule(c, x if right else x - 80, y, 80)
            continue
        rows = [(areas[i][0], True, 9)] + ([(areas[i][1], False, 8)] if areas[i][1] else [])
        for k, (value, bold, size) in enumerate(rows):
            base = y + 10 * (len(rows) - 1 - k) if math.sin(a) > 0 else y - 8 - 10 * k
            c.setFillColor(INK if bold else MUTED)
            c.setFont(FONTS['bold'] if bold else FONTS['regular'], size)
            (c.drawString if right else c.drawRightString)(x, base, value)

    y = cy - r - 52
    for label in ['LOWEST AREA AND ITS SCORE', 'ONE SMALL HABIT FOR IT', 'WHEN AND WHERE I WILL DO IT']:
        text(c, 36, y, label, 8, True, MUTED)
        rule(c, 200, y - 3, width - 236)
        y -= 28
    text(c, 36, y - 6, 'HOW TO SCORE  1 = far from where I want it    10 = right where I want it    Shade from the center out',
         9, color=MUTED)


def check(path, pagesize, url_path, required_text):
    """Check the file users will actually download, including page dimensions."""
    pdf = PdfReader(path)
    assert len(pdf.pages) == 1
    page = pdf.pages[0]
    assert abs(float(page.mediabox.width) - pagesize[0]) < 0.1
    assert abs(float(page.mediabox.height) - pagesize[1]) < 0.1
    content = page.extract_text()
    for value in required_text + ['productifyapp.org' + url_path]:
        assert value in content, (path.name, value)
    assert [a.get_object()['/A']['/URI'] for a in page.get('/Annots', [])] == [
        'https://productifyapp.org' + url_path
    ]
    return content


def check_pages(path, pagesize, url_path, page_texts):
    """Multi-page version of check(): every page gets its own required text and footer link."""
    pdf = PdfReader(path)
    assert len(pdf.pages) == len(page_texts), (path.name, len(pdf.pages))
    contents = []
    for page, required_text in zip(pdf.pages, page_texts):
        assert abs(float(page.mediabox.width) - pagesize[0]) < 0.1
        assert abs(float(page.mediabox.height) - pagesize[1]) < 0.1
        content = page.extract_text()
        for value in required_text + ['productifyapp.org' + url_path]:
            assert value in content, (path.name, value)
        assert [a.get_object()['/A']['/URI'] for a in page.get('/Annots', [])] == [
            'https://productifyapp.org' + url_path
        ]
        contents.append(content)
    return contents


def build_dated(year=DATED_YEAR):
    """The dated edition: 12 monthly sheets in one PDF (both week starts, both sizes) and a dated year in pixels."""
    generated = []
    for size_name, size in [('a4', A4), ('letter', letter)]:
        pagesize = landscape(size)
        for start in ['monday', 'sunday']:
            path = OUTPUT / f'habit-tracker-{year}-monthly-{size_name}-{start}.pdf'
            c = new_canvas(path, pagesize, f'Productify {year} monthly habit tracker - {size_name.upper()}, {start.title()} start',
                           f'Free printable {year} habit tracker for personal use')
            for month in range(1, 13):
                monthly_dated(c, *pagesize, size_name.upper(), year, month, start)
                c.showPage()
            c.save()
            contents = check_pages(path, pagesize, PRINTABLE_PATH,
                                   [[f'{name} {year}', f'{year} habit tracker'] for name in MONTH_NAMES])
            for month, content in enumerate(contents, 1):
                tokens = content.split()
                days = calendar.monthrange(year, month)[1]
                assert str(days) in tokens and (days == 31 or str(days + 1) not in tokens), (path.name, month)
            generated.append(path.name)

        path = OUTPUT / f'year-in-pixels-{year}-{size_name}.pdf'
        c = new_canvas(path, size, f'Productify year in pixels {year} - {size_name.upper()}',
                       f'Free printable {year} year in pixels tracker for personal use')
        year_in_pixels(c, *size, size_name.upper(), year)
        c.showPage()
        c.save()
        content = check(path, size, PIXELS_PATH, [f'Year in pixels {year}', 'MY COLOR KEY'])
        positions = [content.index(month) for month in MONTHS]
        assert positions == sorted(positions)
        generated.append(path.name)

    assert len(generated) == 6
    print(f'Built and checked {len(generated)} dated {year} PDFs:', ', '.join(generated))


def build_wheel():
    """Wheel of life: a labelled page and a blank page in one PDF, A4 and US Letter."""
    for size_name, size in [('a4', A4), ('letter', letter)]:
        path = OUTPUT / f'wheel-of-life-{size_name}.pdf'
        c = new_canvas(path, size, f'Productify wheel of life - {size_name.upper()}',
                       'Free printable wheel of life for personal use')
        for areas in (WHEEL_AREAS, None):
            wheel_of_life(c, *size, size_name.upper(), areas)
            c.showPage()
        c.save()
        check_pages(path, size, WHEEL_PATH, [['Wheel of life', 'Finances', 'ONE SMALL HABIT FOR IT'],
                                             ['Wheel of life (blank)', 'ONE SMALL HABIT FOR IT']])
    print('Built and checked 2 wheel of life PDFs')


def new_canvas(path, pagesize, title, subject):
    c = canvas.Canvas(str(path), pagesize=pagesize, pageCompression=1, invariant=1)
    c.setTitle(title)
    c.setAuthor('Productify')
    c.setSubject(subject)
    return c


def build():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    generated = []
    for size_name, size in [('a4', A4), ('letter', letter)]:
        for layout in ['monthly', 'weekly-monday', 'weekly-sunday']:
            pagesize = landscape(size) if layout == 'monthly' else size
            path = OUTPUT / f'habit-tracker-{layout}-{size_name}.pdf'
            c = new_canvas(path, pagesize, f'Productify {layout.replace("-", " ")} habit tracker - {size_name.upper()}',
                           'Free printable habit tracker for personal use')
            if layout == 'monthly':
                monthly(c, *pagesize, size_name.upper())
            else:
                weekly(c, *pagesize, size_name.upper(), layout.split('-')[1])
            c.showPage()
            c.save()
            content = check(path, pagesize, PRINTABLE_PATH, ['habit tracker'])
            if layout == 'monthly':
                assert all(str(day) in content.splitlines() for day in range(1, 32))
            else:
                ordered = DAYS if layout.endswith('monday') else DAYS[-1:] + DAYS[:-1]
                positions = [content.index(day) for day in ordered]
                assert positions == sorted(positions)
            generated.append(path.name)

        # 30-day trackers: one habit in weekly rows (portrait), or up to eight habits (landscape).
        for layout, pagesize, draw in [('single', size, thirty_day_single), ('multi', landscape(size), thirty_day_multi)]:
            path = OUTPUT / f'30-day-habit-tracker-{layout}-{size_name}.pdf'
            c = new_canvas(path, pagesize, f'Productify 30-day habit tracker ({layout} habit) - {size_name.upper()}',
                           'Free printable 30-day habit tracker for personal use')
            draw(c, *pagesize, size_name.upper())
            c.showPage()
            c.save()
            content = check(path, pagesize, THIRTY_DAY_PATH, ['30-day habit tracker'])
            assert all(str(day) in content.splitlines() for day in range(1, 31))
            assert '31' not in content.splitlines()
            generated.append(path.name)

        path = OUTPUT / f'dry-january-tracker-{size_name}.pdf'
        c = new_canvas(path, size, f'Productify Dry January tracker - {size_name.upper()}',
                       'Free printable 31-day alcohol-free tracker for personal use')
        dry_month(c, *size, size_name.upper())
        c.showPage()
        c.save()
        content = check(path, size, DRY_PATH, ['Dry January tracker', 'MONEY SAVED'])
        assert all(str(day) in content.splitlines() for day in range(1, 32))
        generated.append(path.name)

        path = OUTPUT / f'year-in-pixels-{size_name}.pdf'
        c = new_canvas(path, size, f'Productify year in pixels - {size_name.upper()}',
                       'Free printable year in pixels tracker for personal use')
        year_in_pixels(c, *size, size_name.upper())
        c.showPage()
        c.save()
        content = check(path, size, PIXELS_PATH, ['Year in pixels', 'MY COLOR KEY'])
        positions = [content.index(month) for month in MONTHS]
        assert positions == sorted(positions)
        generated.append(path.name)

    assert len(generated) == 14
    print(f'Built and checked {len(generated)} one-page PDFs:', ', '.join(generated))

    build_wheel()
    build_dated()

    # German, French, Japanese and Korean editions for the /xx/tools/ pages.
    from printables_l10n import build_localized
    build_localized()


if __name__ == '__main__':
    build()
