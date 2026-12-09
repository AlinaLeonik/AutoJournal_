from rest_framework import generics
from rest_framework.exceptions import NotFound, ValidationError
from .models import Car
from .serializers import CarSerializer, CarHeaderSerializer
from .utils import get_current_car 


class CarView(generics.RetrieveUpdateAPIView):
    serializer_class = CarSerializer

    def get_object(self):
        return get_current_car(self.request.user)


class CarCreateView(generics.CreateAPIView):
    """Добавить машину: POST /api/car/create/"""
    serializer_class = CarSerializer

    def perform_create(self, serializer):
        if Car.objects.filter(owner=self.request.user).exists():
            raise ValidationError('У вас уже есть автомобиль')
        serializer.save(owner=self.request.user)


class CarHeaderView(generics.RetrieveAPIView):
    serializer_class = CarHeaderSerializer

    def get_object(self):
        return get_current_car(self.request.user)