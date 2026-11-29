from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from apps.cars.models import Car
from .models import Refueling
from .serializers import RefuelingSerializer


class RefuelingViewSet(viewsets.ModelViewSet):
    serializer_class = RefuelingSerializer

    def get_queryset(self):
        return Refueling.objects.filter(car__owner=self.request.user)

    def perform_create(self, serializer):
        try:
            car = self.request.user.car
        except Car.DoesNotExist:
            raise ValidationError('Сначала добавьте автомобиль')
        serializer.save(car=car)