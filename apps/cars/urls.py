from django.urls import path
from .views import CarView, CarCreateView

urlpatterns = [
    path('car/', CarView.as_view()),
    path('car/create/', CarCreateView.as_view()),
]