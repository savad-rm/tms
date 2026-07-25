from django.contrib.auth import login, logout
from django.contrib.auth.models import Group, Permission
from django.db.models import Count
from django.middleware.csrf import get_token
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.permissions import DjangoModelPermissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import record_event

from .models import LoginEvent, User
from .serializers import (
    CurrentUserSerializer,
    LoginSerializer,
    PermissionSerializer,
    RoleSerializer,
    UserAdministrationSerializer,
)


class AdministrationModelPermissions(DjangoModelPermissions):
    perms_map = {
        **DjangoModelPermissions.perms_map,
        "GET": ["%(app_label)s.view_%(model_name)s"],
        "HEAD": ["%(app_label)s.view_%(model_name)s"],
        "OPTIONS": ["%(app_label)s.view_%(model_name)s"],
    }


def _client_ip(request):
    return request.META.get("REMOTE_ADDR")


class CsrfView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        responses=inline_serializer(name="CsrfTokenResponse", fields={"csrfToken": serializers.CharField()})
    )
    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    @extend_schema(request=LoginSerializer, responses={200: CurrentUserSerializer})
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            LoginEvent.objects.create(
                email=request.data.get("email", "")[:254],
                outcome=LoginEvent.Outcome.FAILURE,
                ip_address=_client_ip(request),
                user_agent=request.headers.get("User-Agent", "")[:512],
            )
            serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        login(request, user)
        LoginEvent.objects.create(
            user=user,
            email=user.email,
            outcome=LoginEvent.Outcome.SUCCESS,
            ip_address=_client_ip(request),
            user_agent=request.headers.get("User-Agent", "")[:512],
        )
        return Response(CurrentUserSerializer(user).data)


class LogoutView(APIView):
    @extend_schema(request=None, responses={204: OpenApiResponse(description="Signed out.")})
    def post(self, request):
        LoginEvent.objects.create(
            user=request.user,
            email=request.user.email,
            outcome=LoginEvent.Outcome.LOGOUT,
            ip_address=_client_ip(request),
            user_agent=request.headers.get("User-Agent", "")[:512],
        )
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    @extend_schema(responses=CurrentUserSerializer)
    def get(self, request):
        return Response(CurrentUserSerializer(request.user).data)


class UserAdministrationViewSet(viewsets.ModelViewSet):
    queryset = User.objects.prefetch_related("groups").order_by("display_name", "email")
    serializer_class = UserAdministrationSerializer
    permission_classes = [AdministrationModelPermissions]
    filterset_fields = ["is_active", "is_staff", "department", "groups"]
    search_fields = ["display_name", "email", "department", "job_title"]
    ordering_fields = ["display_name", "email", "date_joined", "last_login"]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def perform_create(self, serializer):
        user = serializer.save()
        record_event(actor=self.request.user, action="user.created", entity=user)

    def perform_update(self, serializer):
        user = serializer.save()
        record_event(actor=self.request.user, action="user.updated", entity=user)


class RoleViewSet(viewsets.ModelViewSet):
    queryset = Group.objects.prefetch_related("permissions").annotate(member_count=Count("user"))
    serializer_class = RoleSerializer
    permission_classes = [AdministrationModelPermissions]
    search_fields = ["name"]
    ordering_fields = ["name", "member_count"]
    http_method_names = ["get", "post", "patch", "head", "options"]


class PermissionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Permission.objects.select_related("content_type").order_by(
        "content_type__app_label", "content_type__model", "codename"
    )
    serializer_class = PermissionSerializer
    permission_classes = [AdministrationModelPermissions]
    filterset_fields = ["content_type__app_label", "content_type__model"]
    search_fields = ["name", "codename", "content_type__app_label"]
