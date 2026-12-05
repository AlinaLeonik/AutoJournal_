from rest_framework import generics
from rest_framework.exceptions import NotFound, ValidationError
from .models import Car
from .serializers import CarSerializer, CarHeaderSerializer


class CarView(generics.RetrieveUpdateAPIView):
    """Показать или изменить свою машину: GET / PUT / PATCH /api/car/"""
    serializer_class = CarSerializer

    def get_object(self):
        try:
            return self.request.user.car
        except Car.DoesNotExist:
            raise NotFound('Автомобиль ещё не добавлен')


class CarCreateView(generics.CreateAPIView):
    """Добавить машину: POST /api/car/create/"""
    serializer_class = CarSerializer

    def perform_create(self, serializer):
        if Car.objects.filter(owner=self.request.user).exists():
            raise ValidationError('У вас уже есть автомобиль')
        serializer.save(owner=self.request.user)


class CarHeaderView(generics.RetrieveAPIView):
    """Данные для шапки кабинета: GET /api/car/header/"""
    serializer_class = CarHeaderSerializer

    def get_object(self):
        try:
            return self.request.user.car
        except Car.DoesNotExist:
            raise NotFound('Автомобиль ещё не добавлен')