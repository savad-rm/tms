from rest_framework.routers import DefaultRouter

from .views import LabelPrintJobViewSet, LabelTemplateViewSet

router = DefaultRouter()
router.register("templates", LabelTemplateViewSet)
router.register("print-jobs", LabelPrintJobViewSet)
urlpatterns = router.urls
