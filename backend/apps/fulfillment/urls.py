from rest_framework.routers import DefaultRouter

from .views import (
    CustomerOrderViewSet,
    InvoiceEvidenceViewSet,
    ShipmentViewSet,
    SupplierOrderViewSet,
    TenderClosureViewSet,
)

router = DefaultRouter()
router.register("customer-orders", CustomerOrderViewSet)
router.register("supplier-orders", SupplierOrderViewSet)
router.register("shipments", ShipmentViewSet)
router.register("invoices", InvoiceEvidenceViewSet)
router.register("closures", TenderClosureViewSet)
urlpatterns = router.urls
