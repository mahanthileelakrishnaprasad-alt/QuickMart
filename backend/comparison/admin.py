from django.contrib import admin
from .models import *
admin.site.register([Platform, CatalogProduct, ProductPrice])
