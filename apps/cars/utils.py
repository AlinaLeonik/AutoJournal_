from rest_framework.exceptions import NotFound
from apps.cars.models import Car


def get_current_car(user):
    """
    Возвращает автомобиль пользователя.
    В будущем (при поддержке нескольких машин) эта функция будет брать текущую из сессии.
    """
    try:
        return user.car
    except Car.DoesNotExist:
        raise NotFound('Автомобиль ещё не добавлен')