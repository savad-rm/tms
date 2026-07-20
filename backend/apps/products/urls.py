from rest_framework.routers import DefaultRouter

from .views import ManufacturerViewSet, ProductCategoryViewSet, ProductViewSet

router = DefaultRouter()
router.register("categories", ProductCategoryViewSet, basename="product-category")
router.register("manufacturers", ManufacturerViewSet, basename="manufacturer")
router.register("", ProductViewSet, basename="product")
urlpatterns = router.urls
