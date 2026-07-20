from rest_framework.routers import DefaultRouter

from .views import ApprovalInstanceViewSet, WorkflowViewSet

router = DefaultRouter()
router.register("workflows", WorkflowViewSet, basename="approval-workflow")
router.register("instances", ApprovalInstanceViewSet, basename="approval-instance")
urlpatterns = router.urls
