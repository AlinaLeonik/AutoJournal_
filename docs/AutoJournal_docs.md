# AutoJournal — документация дипломного проекта

Стек: Python, Django, Django REST Framework, PostgreSQL, JWT-авторизация.

Документ состоит из частей:

1. Описание проекта (что и зачем делаем)
2. Архитектура и структура папок
3. Настройка окружения и создание проекта
4. Пошаговый план разработки (модели → API → аналитика → отчёты)
5. Тестирование и чек-лист сдачи

---

## Часть 1. Описание проекта

**AutoJournal** — веб-приложение для учёта информации об автомобиле. Пользователь заводит личный кабинет, добавляет свою машину и ведёт журнал: заправки и техническое обслуживание (ТО). Приложение считает расход топлива, показывает, сколько денег уходит на машину, и умеет формировать отчёт.

### Что должен уметь проект

**1. Авторизация через токены (JWT)**
- регистрация нового пользователя;
- вход по логину и паролю → получение пары токенов (access и refresh);
- обновление access-токена по refresh-токену;
- выход (refresh-токен попадает в чёрный список);
- все данные доступны только авторизованному пользователю, и каждый видит только свои записи.

**2. Личный кабинет**

Верхняя строка (шапка) всегда на виду и показывает:
- автомобиль: марка, модель, год выпуска;
- средний расход топлива (л/100 км);
- текущий пробег.

Под шапкой — вкладки:

| Вкладка | Что в ней |
|---|---|
| **Обзор** | открывается сразу после входа; последние 5 записей, добавленных в любую вкладку (заправки и ТО вместе) |
| **Заправки** | список заправок и кнопка «Добавить»; форма: тип бензина (необязательно), сколько литров **или** сколько потрачено денег (на выбор пользователя), пробег (для расчёта расхода), дата |
| **ТО** | список работ и кнопка «Добавить»; форма: вид работ, пробег, на котором выполнена работа/замена детали, потраченная сумма, дата |
| **Аналитика** | сумма расходов за месяц и за год; процент каждой категории (заправки, ТО и т.д.) от общих трат |
| **Создать отчёт** | формирование отчёта по операциям (в нём у каждой операции указана дата) и скачивание файла; дополнительно — выгрузка в Google Таблицы |

**3. Даты по умолчанию**

В каждой форме есть поле даты. По умолчанию подставляется сегодняшняя дата, но пользователь может её изменить (например, внести заправку задним числом).

### Ключевые бизнес-правила

- В заправке пользователь указывает **литры или сумму** (достаточно одного из двух). Если указано только одно, второе остаётся пустым. Если указаны оба, цена за литр считается автоматически.
- Тип топлива необязателен.
- Пробег в шапке = максимальный пробег среди всех записей (или пробег, указанный в профиле авто).
- Расход считается по заправкам, где указаны и литры, и пробег: `(литры / пройденные км) * 100`.
- Пользователь видит и меняет только свои данные.

---

## Часть 2. Архитектура и структура папок

### Общая схема

```
Клиент (браузер / фронтенд)
        │  HTTP + JSON, заголовок Authorization: Bearer <access>
        ▼
Django REST Framework (API)
   ├── accounts  — регистрация, вход, токены
   ├── cars      — автомобиль пользователя, шапка (сводка)
   ├── fuel      — заправки
   ├── service   — ТО
   ├── analytics — обзор, аналитика
   └── reports   — создание и скачивание отчётов
        │  ORM
        ▼
    PostgreSQL
```

Фронтенд можно сделать любым: простые HTML + JS страницы (`fetch`) или React. Для диплома достаточно HTML/JS; backend от этого не меняется.

### Структура проекта

```
autojournal/
├── manage.py
├── requirements.txt
├── .env                    # секреты (НЕ коммитить)
├── .env.example            # пример без секретов
├── .gitignore
├── README.md
├── config/                 # настройки проекта
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── apps/
│   ├── accounts/           # регистрация, JWT
│   │   ├── serializers.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── cars/
│   │   ├── models.py       # Car
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── services.py     # расчёт расхода и пробега
│   │   └── urls.py
│   ├── fuel/
│   │   ├── models.py       # Refueling
│   │   ├── serializers.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── service/
│   │   ├── models.py       # ServiceRecord
│   │   ├── serializers.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── analytics/
│   │   ├── views.py        # обзор и аналитика
│   │   └── urls.py
│   └── reports/
│       ├── views.py
│       ├── generators.py   # генерация XLSX / Google
│       └── urls.py
├── frontend/               # статические страницы (по желанию)
│   ├── index.html
│   ├── login.html
│   ├── dashboard.html
│   └── js/
│       ├── api.js          # fetch + токены
│       └── dashboard.js
└── tests/
```

Почему так: каждая часть логики живёт в своём приложении, поэтому код проще читать, тестировать и защищать на дипломе.

---

## Часть 3. Настройка окружения и создание проекта

### Шаг 1. Установить необходимое

- Python 3.11+ (проверка: `python --version`)
- PostgreSQL 15+ (во время установки запомните пароль пользователя `postgres`)
- Git и редактор кода (VS Code или PyCharm)

### Шаг 2. Создать папку и виртуальное окружение

```bash
mkdir autojournal
cd autojournal
python -m venv venv

# Windows:
venv\Scripts\activate
# Linux / macOS:
source venv/bin/activate
```

### Шаг 3. Установить зависимости

```bash
pip install django djangorestframework djangorestframework-simplejwt psycopg2-binary python-dotenv django-cors-headers openpyxl
pip freeze > requirements.txt
```

Назначение пакетов:
- `djangorestframework` — API;
- `djangorestframework-simplejwt` — JWT-токены;
- `psycopg2-binary` — драйвер PostgreSQL;
- `python-dotenv` — чтение `.env`;
- `django-cors-headers` — разрешает запросы с фронтенда;
- `openpyxl` — генерация Excel-отчётов.

### Шаг 4. Создать базу данных в PostgreSQL

Откройте `psql` (или pgAdmin) и выполните:

```sql
CREATE DATABASE autojournal;
CREATE USER autojournal_user WITH PASSWORD 'ваш_пароль';
GRANT ALL PRIVILEGES ON DATABASE autojournal TO autojournal_user;
\c autojournal
GRANT ALL ON SCHEMA public TO autojournal_user;
ALTER DATABASE autojournal OWNER TO autojournal_user;
```

### Шаг 5. Создать проект Django и приложения

```bash
django-admin startproject config .
mkdir apps
# создаём приложения внутри apps/
python manage.py startapp accounts apps/accounts
```

Команда `startapp` с путём требует, чтобы папка уже существовала: создайте пустые папки `apps/accounts`, `apps/cars`, `apps/fuel`, `apps/service`, `apps/analytics`, `apps/reports`, затем:

```bash
python manage.py startapp accounts apps/accounts
python manage.py startapp cars apps/cars
python manage.py startapp fuel apps/fuel
python manage.py startapp service apps/service
python manage.py startapp analytics apps/analytics
python manage.py startapp reports apps/reports
```

В каждом `apps/<name>/apps.py` поправьте `name`, например:

```python
class CarsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.cars'
```

Создайте пустой `apps/__init__.py`.

### Шаг 6. Файл `.env`

```
SECRET_KEY=сгенерируйте-длинную-случайную-строку
DEBUG=True
DB_NAME=autojournal
DB_USER=autojournal_user
DB_PASSWORD=ваш_пароль
DB_HOST=localhost
DB_PORT=5432
```

Добавьте в `.gitignore`: `venv/`, `.env`, `__pycache__/`, `*.pyc`.

### Шаг 7. Настроить `config/settings.py`

```python
import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv('SECRET_KEY')
DEBUG = os.getenv('DEBUG') == 'True'
ALLOWED_HOSTS = ['localhost', '127.0.0.1']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # сторонние
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    # наши приложения
    'apps.accounts',
    'apps.cars',
    'apps.fuel',
    'apps.service',
    'apps.analytics',
    'apps.reports',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',   # должен быть первым
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': os.getenv('DB_HOST'),
        'PORT': os.getenv('DB_PORT'),
    }
}

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=30),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
}

CORS_ALLOWED_ORIGINS = [
    'http://localhost:3000',
    'http://127.0.0.1:5500',
]

LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Minsk'
USE_TZ = True
```

Остальные стандартные настройки (`TEMPLATES`, `ROOT_URLCONF`, `STATIC_URL` и т.д.) оставьте как сгенерировал Django.

### Шаг 8. Первый запуск

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Если открывается `http://127.0.0.1:8000/admin/` и вход суперпользователем работает, окружение настроено правильно.

**Частые ошибки:**
- `password authentication failed` — неверный пароль в `.env`;
- `permission denied for schema public` — не выполнен `GRANT ALL ON SCHEMA public`;
- `No module named 'apps'` — нет `apps/__init__.py` или запуск не из корня проекта.

---

## Часть 4. Пошаговый план разработки

Делайте строго по порядку: каждый шаг опирается на предыдущий. После каждого шага запускайте `python manage.py runserver` и проверяйте, что ничего не сломалось.

### Шаг 1. Авторизация через токены (приложение accounts)

Задача: регистрация, вход (выдача access и refresh), обновление токена, выход.

`apps/accounts/serializers.py`:

```python
from django.contrib.auth.models import User
from rest_framework import serializers


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'password')

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)
```

`apps/accounts/views.py`:

```python
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django.contrib.auth.models import User
from .serializers import RegisterSerializer


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = (permissions.AllowAny,)


class LogoutView(APIView):
    def post(self, request):
        try:
            token = RefreshToken(request.data['refresh'])
            token.blacklist()
        except (KeyError, TokenError):
            return Response({'detail': 'Неверный токен'}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_205_RESET_CONTENT)
```

`apps/accounts/urls.py`:

```python
from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import RegisterView, LogoutView

urlpatterns = [
    path('register/', RegisterView.as_view()),
    path('login/', TokenObtainPairView.as_view()),
    path('token/refresh/', TokenRefreshView.as_view()),
    path('logout/', LogoutView.as_view()),
]
```

`config/urls.py`:

```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('apps.accounts.urls')),
    path('api/', include('apps.cars.urls')),
    path('api/', include('apps.fuel.urls')),
    path('api/', include('apps.service.urls')),
    path('api/', include('apps.analytics.urls')),
    path('api/', include('apps.reports.urls')),
]
```

Как работают токены:
1. `POST /api/auth/login/` с `username` и `password` возвращает `access` и `refresh`.
2. Клиент отправляет `access` в каждом запросе: `Authorization: Bearer <access>`.
3. Когда `access` истёк (30 минут), клиент вызывает `POST /api/auth/token/refresh/` с `refresh` и получает новую пару.
4. При выходе вызывается `POST /api/auth/logout/`, `refresh` попадает в чёрный список.

Проверка: в Postman или через `curl` зарегистрируйте пользователя, войдите и вызовите любой защищённый адрес с токеном и без него (без токена должно быть 401).

### Шаг 2. Модель автомобиля (приложение cars)

`apps/cars/models.py`:

```python
from django.conf import settings
from django.db import models


class Car(models.Model):
    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='car'
    )
    brand = models.CharField('Марка', max_length=50)
    model = models.CharField('Модель', max_length=50)
    year = models.PositiveSmallIntegerField('Год выпуска')
    start_mileage = models.PositiveIntegerField('Начальный пробег, км', default=0)

    def __str__(self):
        return f'{self.brand} {self.model} ({self.year})'
```

У одного пользователя здесь одна машина (`OneToOneField`). Если захотите несколько машин, замените на `ForeignKey` и добавьте выбор машины в интерфейсе.

### Шаг 3. Модель заправок (приложение fuel)

`apps/fuel/models.py`:

```python
from django.db import models
from django.utils import timezone
from apps.cars.models import Car


class Refueling(models.Model):
    class FuelType(models.TextChoices):
        AI92 = 'AI92', 'АИ-92'
        AI95 = 'AI95', 'АИ-95'
        AI98 = 'AI98', 'АИ-98'
        DIESEL = 'DT', 'Дизель'
        GAS = 'GAS', 'Газ'

    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name='refuelings')
    date = models.DateField('Дата', default=timezone.localdate)
    fuel_type = models.CharField('Тип топлива', max_length=10, choices=FuelType.choices, blank=True)
    liters = models.DecimalField('Литры', max_digits=7, decimal_places=2, null=True, blank=True)
    cost = models.DecimalField('Сумма', max_digits=10, decimal_places=2, null=True, blank=True)
    mileage = models.PositiveIntegerField('Пробег, км', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']
```

Дата по умолчанию: `default=timezone.localdate` (передаём саму функцию, без скобок, чтобы значение считалось в момент создания записи). Пользователь может передать другую дату, и она сохранится.

### Шаг 4. Модель ТО (приложение service)

`apps/service/models.py`:

```python
from django.db import models
from django.utils import timezone
from apps.cars.models import Car


class ServiceRecord(models.Model):
    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name='services')
    date = models.DateField('Дата', default=timezone.localdate)
    work_type = models.CharField('Вид работ', max_length=200)   # например: замена масла
    mileage = models.PositiveIntegerField('Пробег при замене, км')
    cost = models.DecimalField('Сумма', max_digits=10, decimal_places=2)
    comment = models.TextField('Комментарий', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']
```

### Шаг 5. Миграции и админка

```bash
python manage.py makemigrations accounts cars fuel service
python manage.py migrate
```

Зарегистрируйте модели в `admin.py` каждого приложения (`admin.site.register(Car)` и т.д.) и добавьте через админку тестовые данные. Это быстрый способ проверить, что модели работают.

### Шаг 6. Сервисный слой: пробег и расход (cars/services.py)

Логику расчётов держим отдельно от views, так её проще тестировать.

```python
from decimal import Decimal


def get_current_mileage(car):
    values = [car.start_mileage]
    values += [m for m in car.refuelings.exclude(mileage=None).values_list('mileage', flat=True)]
    values += list(car.services.values_list('mileage', flat=True))
    return max(values)


def get_avg_consumption(car):
    # метод по заправкам: литры считаем без самой первой заправки
    rows = list(
        car.refuelings.exclude(mileage=None).exclude(liters=None).order_by('mileage')
    )
    if len(rows) < 2:
        return None
    distance = rows[-1].mileage - rows[0].mileage
    if distance <= 0:
        return None
    liters = sum((r.liters for r in rows[1:]), Decimal('0'))
    return round(liters / distance * 100, 2)
```

Расход получается точнее, если пользователь заправляет бак до полного. Это стоит написать в пояснении к форме.

### Шаг 7. Сериализаторы и API для машины, заправок и ТО

`apps/cars/serializers.py`:

```python
from rest_framework import serializers
from .models import Car
from .services import get_current_mileage, get_avg_consumption


class CarSerializer(serializers.ModelSerializer):
    class Meta:
        model = Car
        fields = ('id', 'brand', 'model', 'year', 'start_mileage')


class CarHeaderSerializer(serializers.ModelSerializer):
    mileage = serializers.SerializerMethodField()
    avg_consumption = serializers.SerializerMethodField()

    class Meta:
        model = Car
        fields = ('brand', 'model', 'year', 'mileage', 'avg_consumption')

    def get_mileage(self, obj):
        return get_current_mileage(obj)

    def get_avg_consumption(self, obj):
        return get_avg_consumption(obj)
```

`apps/cars/views.py`:

```python
from rest_framework import generics
from rest_framework.exceptions import NotFound
from .models import Car
from .serializers import CarSerializer, CarHeaderSerializer


class CarView(generics.RetrieveUpdateAPIView):
    # GET / PUT / PATCH /api/car/
    serializer_class = CarSerializer

    def get_object(self):
        try:
            return self.request.user.car
        except Car.DoesNotExist:
            raise NotFound('Автомобиль ещё не добавлен')


class CarCreateView(generics.CreateAPIView):
    # POST /api/car/create/
    serializer_class = CarSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class CarHeaderView(generics.RetrieveAPIView):
    # GET /api/car/header/ - данные для верхней строки
    serializer_class = CarHeaderSerializer

    def get_object(self):
        return self.request.user.car
```

`apps/cars/urls.py`:

```python
from django.urls import path
from .views import CarView, CarCreateView, CarHeaderView

urlpatterns = [
    path('car/', CarView.as_view()),
    path('car/create/', CarCreateView.as_view()),
    path('car/header/', CarHeaderView.as_view()),
]
```

`apps/fuel/serializers.py` (с проверкой «литры или сумма»):

```python
from rest_framework import serializers
from .models import Refueling


class RefuelingSerializer(serializers.ModelSerializer):
    price_per_liter = serializers.SerializerMethodField()

    class Meta:
        model = Refueling
        fields = ('id', 'date', 'fuel_type', 'liters', 'cost', 'mileage', 'price_per_liter')

    def get_price_per_liter(self, obj):
        if obj.liters and obj.cost:
            return round(obj.cost / obj.liters, 2)
        return None

    def validate(self, attrs):
        liters = attrs.get('liters', getattr(self.instance, 'liters', None))
        cost = attrs.get('cost', getattr(self.instance, 'cost', None))
        if not liters and not cost:
            raise serializers.ValidationError('Укажите литры или сумму')
        return attrs
```

`apps/fuel/views.py` и `urls.py` (пользователь видит только свои записи):

```python
# views.py
from rest_framework import viewsets
from .models import Refueling
from .serializers import RefuelingSerializer


class RefuelingViewSet(viewsets.ModelViewSet):
    serializer_class = RefuelingSerializer

    def get_queryset(self):
        return Refueling.objects.filter(car__owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(car=self.request.user.car)


# urls.py
from rest_framework.routers import DefaultRouter
from .views import RefuelingViewSet

router = DefaultRouter()
router.register('refuelings', RefuelingViewSet, basename='refueling')
urlpatterns = router.urls
```

Приложение `service` делается по тому же шаблону: `ServiceRecordSerializer` (поля `id, date, work_type, mileage, cost, comment`), `ServiceRecordViewSet`, адрес `service-records`.

Готовые адреса API:

| Метод | Адрес | Что делает |
|---|---|---|
| POST | `/api/auth/register/` | регистрация |
| POST | `/api/auth/login/` | вход, выдача токенов |
| POST | `/api/auth/token/refresh/` | обновление токена |
| POST | `/api/auth/logout/` | выход |
| GET | `/api/car/header/` | верхняя строка (авто, расход, пробег) |
| GET/POST/PUT/DELETE | `/api/refuelings/` | заправки |
| GET/POST/PUT/DELETE | `/api/service-records/` | ТО |

### Шаг 8. Вкладка «Обзор»: последние 5 записей из любых вкладок (analytics)

Записи из двух таблиц объединяем в Python и сортируем по времени добавления.

`apps/analytics/views.py`:

```python
from django.db.models import Sum
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView


class OverviewView(APIView):
    def get(self, request):
        car = request.user.car
        items = []
        for r in car.refuelings.order_by('-created_at')[:5]:
            items.append({
                'type': 'fuel', 'id': r.id, 'title': 'Заправка',
                'date': r.date, 'created_at': r.created_at,
                'cost': r.cost, 'liters': r.liters,
            })
        for s in car.services.order_by('-created_at')[:5]:
            items.append({
                'type': 'service', 'id': s.id, 'title': s.work_type,
                'date': s.date, 'created_at': s.created_at,
                'cost': s.cost, 'mileage': s.mileage,
            })
        items.sort(key=lambda x: x['created_at'], reverse=True)
        return Response(items[:5])
```

Из каждой таблицы берём по 5 последних, потом сортируем общий список и оставляем 5: так в результат гарантированно попадут именно последние добавленные записи.

### Шаг 9. Вкладка «Аналитика»: суммы за месяц и год, проценты по категориям

Там же, в `apps/analytics/views.py`:

```python
class AnalyticsView(APIView):
    # GET /api/analytics/?year=2026&month=11
    def get(self, request):
        car = request.user.car
        today = timezone.localdate()
        year = int(request.query_params.get('year', today.year))
        month = int(request.query_params.get('month', today.month))

        def summary(**flt):
            fuel = car.refuelings.filter(**flt).aggregate(s=Sum('cost'))['s'] or 0
            service = car.services.filter(**flt).aggregate(s=Sum('cost'))['s'] or 0
            total = fuel + service
            pct = lambda v: round(v / total * 100, 1) if total else 0
            return {
                'total': total,
                'categories': [
                    {'name': 'Заправки', 'sum': fuel, 'percent': pct(fuel)},
                    {'name': 'ТО', 'sum': service, 'percent': pct(service)},
                ],
            }

        return Response({
            'month': summary(date__year=year, date__month=month),
            'year': summary(date__year=year),
        })
```

`apps/analytics/urls.py`:

```python
from django.urls import path
from .views import OverviewView, AnalyticsView

urlpatterns = [
    path('overview/', OverviewView.as_view()),
    path('analytics/', AnalyticsView.as_view()),
]
```

Важно: если в заправке указаны только литры без суммы, она не попадёт в траты. Подскажите это пользователю в форме или добавьте в профиль «цену за литр по умолчанию».

Если захотите больше категорий (мойка, страховка, штрафы), создайте универсальную модель `Expense` с полем `category` и считайте проценты по ней. Для диплома двух категорий достаточно.

### Шаг 10. Вкладка «Создать отчёт» (reports)

Отчёт содержит все операции за выбранный период, у каждой указана дата. Формат: Excel (`.xlsx`), его можно открыть и в Google Таблицах.

`apps/reports/generators.py`:

```python
from io import BytesIO
from openpyxl import Workbook


def build_report(car, date_from=None, date_to=None):
    fuel = car.refuelings.all()
    service = car.services.all()
    if date_from:
        fuel, service = fuel.filter(date__gte=date_from), service.filter(date__gte=date_from)
    if date_to:
        fuel, service = fuel.filter(date__lte=date_to), service.filter(date__lte=date_to)

    rows = []
    for r in fuel:
        rows.append((r.date, 'Заправка', r.get_fuel_type_display(), r.liters, r.mileage, r.cost))
    for s in service:
        rows.append((s.date, 'ТО', s.work_type, None, s.mileage, s.cost))
    rows.sort(key=lambda x: x[0])

    wb = Workbook()
    ws = wb.active
    ws.title = 'Отчёт'
    ws.append(['Дата', 'Тип', 'Описание', 'Литры', 'Пробег, км', 'Сумма'])
    for row in rows:
        ws.append([row[0].strftime('%d.%m.%Y'), *row[1:]])
    total = sum((r[5] or 0) for r in rows)
    ws.append(['', '', '', '', 'Итого:', total])

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
```

`apps/reports/views.py`:

```python
from django.http import HttpResponse
from rest_framework.views import APIView
from .generators import build_report


class ReportView(APIView):
    # GET /api/reports/?date_from=2026-01-01&date_to=2026-12-31
    def get(self, request):
        data = build_report(
            request.user.car,
            request.query_params.get('date_from'),
            request.query_params.get('date_to'),
        )
        response = HttpResponse(
            data,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="autojournal_report.xlsx"'
        return response
```

Адрес добавьте в `apps/reports/urls.py`: `path('reports/', ReportView.as_view())`.

Как скачать файл с токеном: обычная ссылка не передаёт заголовок `Authorization`, поэтому на фронтенде запрос делается через `fetch` и результат превращается в файл:

```javascript
async function downloadReport(dateFrom, dateTo) {
  const token = localStorage.getItem('access');
  const resp = await fetch(`/api/reports/?date_from=${dateFrom}&date_to=${dateTo}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  const blob = await resp.blob();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'autojournal_report.xlsx';
  a.click();
}
```

**Привязка к Google Таблицам (необязательно, как усложнение):**
- простой вариант: пользователь скачивает `.xlsx` и открывает его в Google Таблицах (Файл → Импорт);
- вариант посложнее: библиотека `gspread` и сервисный аккаунт Google Cloud. Нужно включить Google Sheets API, создать сервисный аккаунт, скачать JSON-ключ (хранить вне репозитория), дать аккаунту доступ к таблице и записывать строки методом `worksheet.append_rows(rows)`.

Начните с Excel, а Google добавьте в конце, если останется время.

### Шаг 11. Фронтенд (кратко)

Страницы: `login.html` (вход и регистрация) и `dashboard.html` (шапка + вкладки). Шапка загружается из `/api/car/header/`, вкладки из `/api/overview/`, `/api/refuelings/`, `/api/service-records/`, `/api/analytics/`.

Обёртка над `fetch`, которая подставляет токен и обновляет его при ошибке 401:

```javascript
async function api(url, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...options.headers };
  headers.Authorization = `Bearer ${localStorage.getItem('access')}`;
  let resp = await fetch(url, { ...options, headers });

  if (resp.status === 401) {
    const r = await fetch('/api/auth/token/refresh/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh: localStorage.getItem('refresh') }),
    });
    if (!r.ok) { location.href = 'login.html'; return; }
    const tokens = await r.json();
    localStorage.setItem('access', tokens.access);
    if (tokens.refresh) localStorage.setItem('refresh', tokens.refresh);
    headers.Authorization = `Bearer ${tokens.access}`;
    resp = await fetch(url, { ...options, headers });
  }
  return resp;
}
```

Дата по умолчанию в форме (на стороне интерфейса):

```javascript
document.querySelector('#date').value = new Date().toISOString().slice(0, 10);
```

На бэкенде значение по умолчанию тоже есть (`default=timezone.localdate`), так что запись без даты не сломается.

Если фронтенд открывается как отдельный файл или на другом порту, добавьте его адрес в `CORS_ALLOWED_ORIGINS`. Если раздавать его самим Django, CORS не нужен.

---

## Часть 5. Тестирование и чек-лист сдачи

### Что обязательно протестировать

`apps/fuel/tests.py`, пример:

```python
from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from apps.cars.models import Car


class RefuelingTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alina', password='pass12345')
        Car.objects.create(owner=self.user, brand='Audi', model='A4', year=2015)
        self.client.force_authenticate(self.user)

    def test_requires_liters_or_cost(self):
        resp = self.client.post('/api/refuelings/', {'fuel_type': 'AI95'})
        self.assertEqual(resp.status_code, 400)

    def test_date_defaults_to_today(self):
        resp = self.client.post('/api/refuelings/', {'liters': '30'})
        self.assertEqual(resp.status_code, 201)
        self.assertIsNotNone(resp.data['date'])

    def test_user_sees_only_own_records(self):
        other = User.objects.create_user('other', password='pass12345')
        Car.objects.create(owner=other, brand='BMW', model='X5', year=2018)
        self.client.post('/api/refuelings/', {'liters': '30'})
        self.client.force_authenticate(other)
        self.assertEqual(len(self.client.get('/api/refuelings/').data), 0)
```

Запуск: `python manage.py test`. Поскольку дата в `Refueling.date` не обязательна при отправке, `resp.data['date']` придёт заполненной.

Если в проекте включена пагинация DRF, список придёт в `results`. Сейчас она не включена, поэтому тест выше читает список напрямую.

### Чек-лист готовности

- [ ] проект запускается из чистой папки по README (venv, `pip install -r requirements.txt`, `.env.example`, `migrate`);
- [ ] регистрация, вход, обновление токена и выход работают;
- [ ] защищённые адреса без токена возвращают 401;
- [ ] пользователь не видит чужие записи;
- [ ] шапка показывает марку, модель, год, пробег и расход;
- [ ] «Обзор» показывает 5 последних записей из заправок и ТО вместе;
- [ ] форма заправки принимает литры или сумму, тип топлива необязателен;
- [ ] форма ТО принимает вид работ, пробег и сумму;
- [ ] во всех формах дата по умолчанию сегодняшняя и её можно менять;
- [ ] аналитика показывает суммы за месяц и год и проценты по категориям;
- [ ] отчёт скачивается, в нём у каждой операции есть дата;
- [ ] тесты проходят, секреты не лежат в репозитории.

### Рекомендуемый порядок и сроки

| Этап | Что сделать |
|---|---|
| 1 | Часть 3: окружение, БД, пустой проект запускается |
| 2 | Шаги 1–5: токены, модели, миграции, админка |
| 3 | Шаги 6–7: сервис расчётов и API заправок и ТО |
| 4 | Шаги 8–9: обзор и аналитика |
| 5 | Шаг 10: отчёт в Excel |
| 6 | Шаг 11: фронтенд |
| 7 | Тесты, README, презентация и защита |

### Что можно сказать на защите

- почему JWT, а не сессии: приложение можно использовать с любым клиентом (веб, мобильное), токены не требуют хранить сессию на сервере;
- почему логика расчётов вынесена в `services.py`: её легко тестировать и менять отдельно от API;
- как обеспечена безопасность: пароли хешируются Django, все запросы фильтруются по владельцу машины, секреты в `.env`;
- как считается расход: по заправкам с пробегом, метод «до полного бака»;
- что можно развивать дальше: несколько машин на пользователя, напоминания о ТО по пробегу, графики, мобильное приложение.
