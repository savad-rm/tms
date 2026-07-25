import pytest
from django.contrib.auth.models import Group
from rest_framework.test import APIClient

from apps.identity.models import User


@pytest.mark.django_db
def test_superuser_can_create_role_and_staff_account():
    administrator = User.objects.create_superuser(
        email="administrator@example.com", password="AdminPassword123!", display_name="Administrator"
    )
    client = APIClient()
    client.force_authenticate(administrator)
    role_response = client.post(
        "/api/v1/auth/roles/", {"name": "Tender Coordinators", "permissions": []}, format="json"
    )
    assert role_response.status_code == 201
    role = Group.objects.get(name="Tender Coordinators")
    user_response = client.post(
        "/api/v1/auth/users/",
        {
            "email": "coordinator@example.com",
            "display_name": "Tender Coordinator",
            "department": "Tender Operations",
            "job_title": "Coordinator",
            "password": "InitialPassword123!",
            "groups": [role.id],
            "is_active": True,
            "is_staff": False,
            "must_change_password": True,
        },
        format="json",
    )
    assert user_response.status_code == 201
    assert "password" not in user_response.data
    created = User.objects.get(email="coordinator@example.com")
    assert created.check_password("InitialPassword123!")
    assert list(created.groups.values_list("name", flat=True)) == ["Tender Coordinators"]
    assert created.must_change_password is True


@pytest.mark.django_db
def test_regular_user_cannot_access_user_administration():
    user = User.objects.create_user(
        email="regular@example.com", password="RegularPassword123!", display_name="Regular User"
    )
    client = APIClient()
    client.force_authenticate(user)
    response = client.get("/api/v1/auth/users/")
    assert response.status_code == 403
