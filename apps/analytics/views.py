from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cars.models import Car

LIMIT = 5


class OverviewView(APIView):
    """Последние 5 записей из заправок и ТО: GET /api/overview/"""

    def get(self, request):
        try:
            car = request.user.car
        except Car.DoesNotExist:
            raise NotFound('Автомобиль ещё не добавлен')

        items = []

        for r in car.refuelings.order_by('-created_at')[:LIMIT]:
            items.append({
                'type': 'fuel',
                'id': r.id,
                'title': f'Заправка {r.get_fuel_type_display()}'.strip(),
                'date': r.date,
                'created_at': r.created_at,
                'liters': r.liters,
                'cost': r.cost,
                'mileage': r.mileage,
            })

        for s in car.services.order_by('-created_at')[:LIMIT]:
            items.append({
                'type': 'service',
                'id': s.id,
                'title': s.work_type,
                'date': s.date,
                'created_at': s.created_at,
                'liters': None,
                'cost': s.cost,
                'mileage': s.mileage,
            })

        items.sort(key=lambda item: item['created_at'], reverse=True)
        return Response(items[:LIMIT])