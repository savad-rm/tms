from rest_framework.routers import DefaultRouter

from .views import SampleRequestViewSet

router = DefaultRouter()
router.register("", SampleRequestViewSet, basename="sample")
urlpatterns = router.urls
