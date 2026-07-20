from django.contrib import admin

from .models import SampleRequest, SampleStatusHistory

admin.site.register([SampleRequest, SampleStatusHistory])
