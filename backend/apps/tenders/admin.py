from django.contrib import admin

from .models import NumberSequence, Tender, TenderItem, TenderStatusHistory, TenderTeam

admin.site.register([NumberSequence, Tender, TenderItem, TenderTeam, TenderStatusHistory])
