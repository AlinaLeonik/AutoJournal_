from django.urls import path
from .views import CarView, CarCreateView, CarHeaderView

urlpatterns = [
    path('car/', CarView.as_view()),
    path('car/create/', CarCreateView.as_view()),
    path('car/header/', CarHeaderView.as_view()),
]