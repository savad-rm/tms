from django.contrib import admin

from .models import LabelPrintJob, LabelTemplate

admin.site.register([LabelTemplate, LabelPrintJob])
