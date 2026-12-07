from rest_framework import serializers
from .models import Refueling


class RefuelingSerializer(serializers.ModelSerializer):
    price_per_liter = serializers.SerializerMethodField()
    has_receipt = serializers.SerializerMethodField()

    class Meta:
        model = Refueling
        fields = ('id', 'date', 'fuel_type', 'liters', 'cost', 'mileage', 'price_per_liter', 'receipt', 'has_receipt')

    def get_price_per_liter(self, obj):
        if obj.liters and obj.cost:
            return round(obj.cost / obj.liters, 2)
        return None

    def get_has_receipt(self, obj):
        return bool(obj.receipt)

    def validate(self, attrs):
        liters = attrs.get('liters', getattr(self.instance, 'liters', None))
        cost = attrs.get('cost', getattr(self.instance, 'cost', None))
        if not liters and not cost:
            raise serializers.ValidationError('Укажите литры или сумму')
        receipt = attrs.get('receipt')

        if receipt:
            if receipt.size > 5 * 1024 * 1024: # 5 Мегабайт
                raise serializers.ValidationError({'receipt': 'Файл не должен превышать 5 МБ'})
            ext = str(receipt.name).split('.')[-1].lower()
            if ext not in ['jpg', 'jpeg', 'png', 'webp']:
                raise serializers.ValidationError({'receipt': 'Допустимы только изображения (jpg, jpeg, png, webp)'})
        return attrs