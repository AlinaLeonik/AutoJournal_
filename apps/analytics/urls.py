from django.urls import path
from .views import OverviewView, AnalyticsView, RecordsView

urlpatterns = [
    path('overview/', OverviewView.as_view()),
    path('analytics/', AnalyticsView.as_view()),
    path('records/', RecordsView.as_view()),
]