from rest_framework import serializers
from .models import Expense


class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ('id', 'category', 'date', 'cost', 'mileage', 'description', 'valid_until', 'created_at')

    def validate(self, attrs):
        date = attrs.get('date', getattr(self.instance, 'date', None))
        valid_until = attrs.get('valid_until', getattr(self.instance, 'valid_until', None))

        if valid_until and date and valid_until < date:
            raise serializers.ValidationError({
                'valid_until': 'Срок действия не может быть раньше даты записи'
            })
        return attrs