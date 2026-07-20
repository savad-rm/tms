from django.contrib.auth import login, logout
from django.middleware.csrf import get_token
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import LoginEvent
from .serializers import CurrentUserSerializer, LoginSerializer


def _client_ip(request):
    return request.META.get("REMOTE_ADDR")


class CsrfView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        responses=inline_serializer(
            name="CsrfTokenResponse", fields={"csrfToken": serializers.CharField()}
        )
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
