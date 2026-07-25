from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    CsrfView,
    LoginView,
    LogoutView,
    MeView,
    PermissionViewSet,
    RoleViewSet,
    UserAdministrationViewSet,
)

router = DefaultRouter()
router.register("users", UserAdministrationViewSet, basename="user-administration")
router.register("roles", RoleViewSet, basename="role")
router.register("permissions", PermissionViewSet, basename="permission")

urlpatterns = [
    path("csrf/", CsrfView.as_view(), name="csrf"),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
    path("", include(router.urls)),
]
