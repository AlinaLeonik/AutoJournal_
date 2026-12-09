from django.utils import timezone
from rest_framework import serializers

from .models import Car
from .services import get_avg_consumption, get_current_mileage, get_year_total


class CarSerializer(serializers.ModelSerializer):
    class Meta:
        model = Car
        fields = (
            'id', 'brand', 'model', 'year', 'plate', 'vin',
            'start_mileage', 'service_interval',
        )


class CarHeaderSerializer(serializers.ModelSerializer):
    mileage = serializers.SerializerMethodField()
    avg_consumption = serializers.SerializerMethodField()
    year_total = serializers.SerializerMethodField()

    class Meta:
        model = Car
        fields = (
            'brand', 'model', 'year', 'plate', 'vin',
            'mileage', 'avg_consumption', 'year_total',
        )

    def get_mileage(self, obj):
        return get_current_mileage(obj)

    def get_avg_consumption(self, obj):
        return get_avg_consumption(obj)

    def get_year_total(self, obj):
        return get_year_total(obj, timezone.localdate().year)