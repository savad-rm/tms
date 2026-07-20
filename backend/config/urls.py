from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    path("api/v1/", include("apps.common.urls")),
    path("api/v1/auth/", include("apps.identity.urls")),
    path("api/v1/customers/", include("apps.customers.urls")),
    path("api/v1/products/", include("apps.products.urls")),
    path("api/v1/suppliers/", include("apps.suppliers.urls")),
    path("api/v1/tenders/", include("apps.tenders.urls")),
    path("api/v1/rfqs/", include("apps.rfqs.urls")),
    path("api/v1/documents/", include("apps.documents.urls")),
    path("api/v1/approvals/", include("apps.approvals.urls")),
    path("api/v1/proposals/", include("apps.proposals.urls")),
    path("api/v1/samples/", include("apps.samples.urls")),
    path("api/v1/labels/", include("apps.labels.urls")),
    path("api/v1/fulfillment/", include("apps.fulfillment.urls")),
]
