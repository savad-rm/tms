from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    SupplierCertificationViewSet,
    SupplierContactViewSet,
    SupplierProductViewSet,
    SupplierViewSet,
)

router = DefaultRouter()
router.register("", SupplierViewSet, basename="supplier")

contact_list = SupplierContactViewSet.as_view({"get": "list", "post": "create"})
contact_detail = SupplierContactViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
product_list = SupplierProductViewSet.as_view({"get": "list", "post": "create"})
product_detail = SupplierProductViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
certification_list = SupplierCertificationViewSet.as_view({"get": "list", "post": "create"})
certification_detail = SupplierCertificationViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)

urlpatterns = [
    path("<uuid:supplier_pk>/contacts/", contact_list, name="supplier-contact-list"),
    path("<uuid:supplier_pk>/contacts/<uuid:pk>/", contact_detail, name="supplier-contact-detail"),
    path("<uuid:supplier_pk>/products/", product_list, name="supplier-product-list"),
    path("<uuid:supplier_pk>/products/<uuid:pk>/", product_detail, name="supplier-product-detail"),
    path("<uuid:supplier_pk>/certifications/", certification_list, name="supplier-certification-list"),
    path(
        "<uuid:supplier_pk>/certifications/<uuid:pk>/",
        certification_detail,
        name="supplier-certification-detail",
    ),
    path("", include(router.urls)),
]
