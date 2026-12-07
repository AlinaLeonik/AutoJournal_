from django.urls import path
from .views import ReportView, SaleReportView

urlpatterns = [
    path('reports/', ReportView.as_view()),
    path('reports/sale/', SaleReportView.as_view()),
]