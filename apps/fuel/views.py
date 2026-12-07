from rest_framework import viewsets
from .models import Refueling
from .serializers import RefuelingSerializer
from apps.cars.utils import get_current_car


class RefuelingViewSet(viewsets.ModelViewSet):
    serializer_class = RefuelingSerializer

    def get_queryset(self):
        return Refueling.objects.filter(car__owner=self.request.user)

    def perform_create(self, serializer):
        car = get_current_car(self.request.user)
        serializer.save(car=car)