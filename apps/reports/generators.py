from datetime import date
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from apps.cars.models import Car

HEADERS = ['Дата', 'Тип', 'Описание', 'Литры', 'Пробег, км', 'Сумма']
COLUMN_WIDTHS = [12, 12, 32, 10, 14, 14]


def collect_rows(car: Car, date_from: date | None, date_to: date | None) -> list[tuple]:
    """Заправки и ТО за период одним списком, от старых к новым."""
    fuel = car.refuelings.all()
    service = car.services.all()
    if date_from:
        fuel = fuel.filter(date__gte=date_from)
        service = service.filter(date__gte=date_from)
    if date_to:
        fuel = fuel.filter(date__lte=date_to)
        service = service.filter(date__lte=date_to)

    rows = []
    for r in fuel:
        rows.append((r.date, r.created_at, 'Заправка', r.get_fuel_type_display(),
                     r.liters, r.mileage, r.cost))
    for s in service:
        rows.append((s.date, s.created_at, 'ТО', s.work_type,
                     None, s.mileage, s.cost))

    rows.sort(key=lambda row: (row[0], row[1]))
    # время добавления нужно только для сортировки, в отчёт оно не попадает
    return [(day, kind, text, liters, mileage, cost)
            for day, _, kind, text, liters, mileage, cost in rows]


def build_report(car: Car, date_from: date | None = None,
                 date_to: date | None = None) -> bytes:
    """Excel-файл с операциями за период. Возвращает содержимое файла."""
    rows = collect_rows(car, date_from, date_to)

    wb = Workbook()
    ws = wb.active
    ws.title = 'Отчёт'

    ws.append(HEADERS)
    for cell in ws[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='E5383B')
        cell.alignment = Alignment(horizontal='center')

    for row in rows:
        ws.append(list(row))
        number = ws.max_row
        ws.cell(number, 1).number_format = 'DD.MM.YYYY'
        ws.cell(number, 4).number_format = '0.00'
        ws.cell(number, 6).number_format = '#,##0.00'

    total = sum((row[5] for row in rows if row[5] is not None), Decimal('0'))
    ws.append([None, None, None, None, 'Итого:', total])
    last = ws.max_row
    ws.cell(last, 5).font = Font(bold=True)
    ws.cell(last, 6).font = Font(bold=True)
    ws.cell(last, 6).number_format = '#,##0.00'

    for index, width in enumerate(COLUMN_WIDTHS, start=1):
        ws.column_dimensions[ws.cell(1, index).column_letter].width = width
    ws.freeze_panes = 'A2'

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()