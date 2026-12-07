from django.http import HttpResponse
from datetime import datetime
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from .generators import build_report
from apps.cars.utils import get_current_car
from apps.cars.services import get_current_mileage
from apps.analytics.records import get_unified_records


class ReportView(APIView):
    """Скачивание Excel-отчёта."""
    def get(self, request):
        car = get_current_car(request.user)
        
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        
        if date_from:
            try:
                datetime.strptime(date_from, '%Y-%m-%d')
            except ValueError:
                raise ValidationError({'date_from': 'Неверный формат даты. Используйте ГГГГ-ММ-ДД'})
        
        if date_to:
            try:
                datetime.strptime(date_to, '%Y-%m-%d')
            except ValueError:
                raise ValidationError({'date_to': 'Неверный формат даты. Используйте ГГГГ-ММ-ДД'})

        if date_from and date_to and date_from > date_to:
            raise ValidationError('Дата начала не может быть позже даты окончания')

        cats_str = request.query_params.get('categories')
        categories = cats_str.split(',') if cats_str else None

        data = build_report(car, date_from, date_to, categories)
        
        response = HttpResponse(
            data,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="autojournal_report.xlsx"'
        return response


class SaleReportView(APIView):
    """Отчёт для продажи автомобиля (JSON)."""
    def get(self, request):
        car = get_current_car(request.user)
        
        cats_str = request.query_params.get('categories', 'service,ins,tax,tires,other')
        categories = cats_str.split(',')
        
        valid_cats = ['fuel', 'service', 'ins', 'tax', 'tires', 'other']
        for c in categories:
            if c not in valid_cats:
                raise ValidationError(f'Неверная категория: {c}')

        all_records = get_unified_records(car, record_type='all', limit=10000, offset=0)
        
        filtered_records = [r for r in all_records if r['type'] in categories]
        
        total_sum = sum(float(r['cost'] or 0) for r in filtered_records)
        records_with_receipt = sum(1 for r in filtered_records if r['has_receipt'])

        return Response({
            'car': {
                'brand': car.brand,
                'model': car.model,
                'year': car.year,
                'plate': car.plate,
                'vin': car.vin,
                'mileage': get_current_mileage(car),
            },
            'stats': {
                'records_count': len(filtered_records),
                'records_with_receipt': records_with_receipt,
                'total_sum': total_sum,
            },
            'rows': filtered_records,
        })