from datetime import date

from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.views import APIView

from apps.cars.models import Car
from apps.cars.utils import get_current_car
from .generators import build_report

XLSX_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


def parse_date_param(value: str | None, name: str) -> date | None:
    if not value:
        return None
    try:
        parsed = parse_date(value)
    except ValueError:  # формат верный, но даты не существует, например 2026-02-30
        parsed = None
    if parsed is None:
        raise ValidationError({name: 'Укажите дату в формате ГГГГ-ММ-ДД'})
    return parsed


class ReportView(APIView):
    """Отчёт в Excel: GET /api/reports/?date_from=2026-01-01&date_to=2026-12-31"""

    def get(self, request):
        try:
            car = get_current_car(request.user)
        except Car.DoesNotExist:
            raise NotFound('Автомобиль ещё не добавлен')

        date_from = parse_date_param(request.query_params.get('date_from'), 'date_from')
        date_to = parse_date_param(request.query_params.get('date_to'), 'date_to')
        if date_from and date_to and date_from > date_to:
            raise ValidationError({'date_from': 'Начало периода позже конца'})

        content = build_report(car, date_from, date_to)
        filename = f'autojournal_{timezone.localdate():%Y-%m-%d}.xlsx'
        response = HttpResponse(content, content_type=XLSX_TYPE)
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response