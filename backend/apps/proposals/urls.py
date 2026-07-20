from rest_framework.routers import DefaultRouter

from .views import CommercialProposalViewSet, GenerationJobViewSet, TechnicalProposalViewSet

router = DefaultRouter()
router.register("commercial", CommercialProposalViewSet, basename="commercial-proposal")
router.register("technical", TechnicalProposalViewSet, basename="technical-proposal")
router.register("generation-jobs", GenerationJobViewSet, basename="proposal-generation-job")
urlpatterns = router.urls
