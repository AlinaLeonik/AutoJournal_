from django.urls import path
from .views import ReportView, SaleReportView, ExportCSVView, ImportCSVView

urlpatterns = [
    path('reports/', ReportView.as_view()),
    path('reports/sale/', SaleReportView.as_view()),
    path('export/csv/', ExportCSVView.as_view()),
    path('import/csv/', ImportCSVView.as_view()),
]