from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView

urlpatterns = [
    path('', TemplateView.as_view(template_name='login.html')),
    path('dashboard/', TemplateView.as_view(template_name='dashboard.html')),
    path('admin/', admin.site.urls),
    path('api/', include('apps.cars.urls')),
    path('api/auth/', include('apps.accounts.urls')),
    path('api/', include('apps.fuel.urls')),
    path('api/', include('apps.service.urls')),
    path('api/', include('apps.expenses.urls')),
    path('api/', include('apps.analytics.urls')),
    path('api/', include('apps.reports.urls')),
    
]
