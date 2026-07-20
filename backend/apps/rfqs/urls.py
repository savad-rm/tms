from rest_framework.routers import DefaultRouter

from .views import QuotationViewSet, RfqViewSet

router = DefaultRouter()
router.register("quotations", QuotationViewSet, basename="quotation")
router.register("", RfqViewSet, basename="rfq")
urlpatterns = router.urls
