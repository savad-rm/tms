import os
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parents[2]

SECRET_KEY = os.getenv("TMS_SECRET_KEY", "development-only-change-me")
DEBUG = False
ALLOWED_HOSTS = [v.strip() for v in os.getenv("TMS_ALLOWED_HOSTS", "localhost").split(",") if v]
CSRF_TRUSTED_ORIGINS = [v.strip() for v in os.getenv("TMS_CSRF_TRUSTED_ORIGINS", "").split(",") if v]

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]
THIRD_PARTY_APPS = [
    "corsheaders",
    "rest_framework",
    "django_filters",
    "drf_spectacular",
]
LOCAL_APPS = [
    "apps.common",
    "apps.identity",
    "apps.audit",
    "apps.customers",
    "apps.products",
    "apps.tenders",
    "apps.suppliers",
    "apps.rfqs",
    "apps.documents",
    "apps.approvals",
    "apps.proposals",
    "apps.samples",
    "apps.labels",
    "apps.fulfillment",
]
INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=60,
        conn_health_checks=True,
    )
}

AUTH_USER_MODEL = "identity.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = os.getenv("TMS_TIME_ZONE", "UTC")
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
DATA_UPLOAD_MAX_MEMORY_SIZE = int(os.getenv("TMS_MAX_REQUEST_BYTES", str(30 * 1024 * 1024)))
TMS_MAX_DOCUMENT_BYTES = int(os.getenv("TMS_MAX_DOCUMENT_BYTES", str(25 * 1024 * 1024)))
TMS_REQUIRE_MALWARE_SCAN = os.getenv("TMS_REQUIRE_MALWARE_SCAN", "true").lower() == "true"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "apps.common.pagination.StandardPagination",
    "PAGE_SIZE": 25,
    "EXCEPTION_HANDLER": "apps.common.exceptions.api_exception_handler",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Tender Management System API",
    "DESCRIPTION": "Internal API for tender operations from intake through closure.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "ENUM_NAME_OVERRIDES": {
        "CustomerStatusEnum": "apps.customers.models.Customer.Status",
        "ProductStatusEnum": "apps.products.models.Product.Status",
        "TenderStatusEnum": "apps.tenders.models.Tender.Status",
        "TenderItemStatusEnum": "apps.tenders.models.TenderItem.Status",
        "SupplierStatusEnum": "apps.suppliers.models.Supplier.Status",
        "RfqStatusEnum": "apps.rfqs.models.Rfq.Status",
        "RfqInvitationStatusEnum": "apps.rfqs.models.RfqInvitation.Status",
        "QuotationStatusEnum": "apps.rfqs.models.Quotation.Status",
        "DocumentStatusEnum": "apps.documents.models.Document.Status",
        "DocumentScanStatusEnum": "apps.documents.models.DocumentVersion.ScanStatus",
        "ApprovalStatusEnum": "apps.approvals.models.ApprovalInstance.Status",
        "ApprovalStepStatusEnum": "apps.approvals.models.ApprovalStepInstance.Status",
        "ApprovalDecisionEnum": "apps.approvals.models.ApprovalDecision.Decision",
        "ProposalStatusEnum": "apps.proposals.models.CommercialProposal.Status",
        "TenderOutcomeDecisionEnum": "apps.tenders.models.TenderOutcome.Decision",
        "SampleStatusEnum": "apps.samples.models.SampleRequest.Status",
        "LabelTemplateStatusEnum": "apps.labels.models.LabelTemplate.Status",
        "LabelPrintJobStatusEnum": "apps.labels.models.LabelPrintJob.Status",
        "CustomerOrderStatusEnum": "apps.fulfillment.models.CustomerOrder.Status",
        "SupplierOrderStatusEnum": "apps.fulfillment.models.SupplierOrder.Status",
        "ShipmentStatusEnum": "apps.fulfillment.models.Shipment.Status",
        "InvoiceEvidenceStatusEnum": "apps.fulfillment.models.InvoiceEvidence.Status",
    },
}

CORS_ALLOWED_ORIGINS = [v.strip() for v in os.getenv("TMS_CORS_ALLOWED_ORIGINS", "").split(",") if v]
CORS_ALLOW_CREDENTIALS = True

CELERY_BROKER_URL = os.getenv("TMS_REDIS_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("TMS_REDIS_URL", "redis://localhost:6379/0")
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60
TMS_MAX_LABEL_COPIES = int(os.getenv("TMS_MAX_LABEL_COPIES", "500"))
