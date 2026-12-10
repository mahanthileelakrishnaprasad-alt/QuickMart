from django.urls import path
from . import mock_views as v
urlpatterns = [path("<slug:platform>/", v.html_listing), path("<slug:platform>/api/products/", v.json_listing)]
