# 🚗 AutoJournal

Веб-приложение для учёта информации об автомобиле: заправки, техническое обслуживание, расход топлива, аналитика расходов и отчёты. Дипломный проект курсов по Python.

> **Статус:** 🚧 в разработке

## О проекте

Пользователь создаёт личный кабинет, добавляет свой автомобиль и ведёт журнал заправок и ТО. Приложение считает расход топлива, показывает, сколько денег уходит на машину, и формирует отчёт для скачивания.

## Возможности

- **Вход через токены (JWT):** регистрация, вход, обновление токена, выход
- **Шапка кабинета:** марка, модель и год автомобиля, средний расход топлива, текущий пробег
- **Обзор:** последние 5 записей из любых вкладок
- **Заправки:** тип топлива (необязательно), литры или потраченная сумма, пробег, дата
- **ТО:** вид работ, пробег, на котором выполнена работа, сумма, дата
- **Аналитика:** траты за месяц и за год, доля каждой категории в процентах
- **Отчёт:** все операции с датами, скачивание файла Excel
- **Дата по умолчанию:** в каждой форме подставляется сегодняшняя дата, её можно изменить

## Технологии

| Что | Чем |
|---|---|
| Язык | Python 3 |
| Фреймворк | Django, Django REST Framework |
| База данных | PostgreSQL |
| Авторизация | JWT (`djangorestframework-simplejwt`) |
| Отчёты | `openpyxl` |
| Фронтенд | HTML + JavaScript |

## Структура проекта

```
AutoJournal_/
├── manage.py
├── requirements.txt
├── config/            # настройки проекта (settings, urls)
├── apps/
│   ├── accounts/      # регистрация, вход, токены
│   ├── cars/          # автомобиль, шапка кабинета
│   ├── fuel/          # заправки
│   ├── service/       # ТО
│   ├── analytics/     # обзор и аналитика
│   └── reports/       # создание отчётов
├── frontend/          # страницы интерфейса
└── tests/
```

## Быстрый старт

### 1. Требования

- Python 3.11 или новее
- PostgreSQL 15 или новее
- Git

### 2. Клонировать репозиторий

```bash
git clone https://github.com/AlinaLeonik/AutoJournal_.git
cd AutoJournal_
```

### 3. Виртуальное окружение и зависимости

```bash
python -m venv venv

# Windows (PowerShell):
.\venv\Scripts\activate
# Linux / macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### 4. База данных

В `psql` (SQL Shell) выполните:

```sql
CREATE DATABASE autojournal;
CREATE USER autojournal_user WITH PASSWORD 'ваш_пароль';
GRANT ALL PRIVILEGES ON DATABASE autojournal TO autojournal_user;
\c autojournal
GRANT ALL ON SCHEMA public TO autojournal_user;
ALTER DATABASE autojournal OWNER TO autojournal_user;
```

### 5. Файл `.env`

Создайте файл `.env` в корне проекта (рядом с `manage.py`). Секретный ключ сгенерируйте командой:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Содержимое `.env`:

```
SECRET_KEY='ваш_сгенерированный_ключ'
DEBUG=True
DB_NAME=autojournal
DB_USER=autojournal_user
DB_PASSWORD=ваш_пароль
DB_HOST=localhost
DB_PORT=5432
```

Ключ обязательно в одинарных кавычках. Файл `.env` не попадает в Git.

### 6. Миграции и администратор

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 7. Запуск

```bash
python manage.py runserver
```

Сайт откроется на `http://127.0.0.1:8000/`, админка на `http://127.0.0.1:8000/admin/`.

## API

> Список будет дополняться по мере разработки.

| Метод | Адрес | Описание |
|---|---|---|
| POST | `/api/auth/register/` | регистрация |
| POST | `/api/auth/login/` | вход, выдача токенов |
| POST | `/api/auth/token/refresh/` | обновление токена |
| POST | `/api/auth/logout/` | выход |
| GET | `/api/car/header/` | данные для шапки кабинета |
| GET/POST/PUT/DELETE | `/api/refuelings/` | заправки |
| GET/POST/PUT/DELETE | `/api/service-records/` | ТО |
| GET | `/api/overview/` | последние 5 записей |
| GET | `/api/analytics/` | траты за месяц и год, проценты по категориям |
| GET | `/api/reports/` | скачать отчёт в Excel |

Защищённые адреса требуют заголовок `Authorization: Bearer <access-токен>`.

## Работа над проектом

Задачи и распределение между участниками лежат в файле [Пул_задач.md](Пул_задач.md). Перед началом работы:

```bash
git pull
```

После `git pull`, если добавились миграции или пакеты:

```bash
python manage.py migrate
pip install -r requirements.txt
```

## Команда

- Алина Леоник ([@AlinaLeonik](https://github.com/AlinaLeonik))
- Участник B

## Планы

- [ ] Несколько автомобилей на пользователя
- [ ] Напоминания о ТО по пробегу
- [ ] Графики в аналитике
- [ ] Выгрузка отчёта в Google Таблицы
