from rest_framework.routers import DefaultRouter
from .views import RefuelingViewSet

router = DefaultRouter()
router.register('refuelings', RefuelingViewSet, basename='refueling')

urlpatterns = router.urls