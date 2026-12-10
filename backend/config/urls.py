from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path
urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("accounts.urls")), path("api/", include("comparison.urls")), path("api/", include("marketplace.urls")),
    path("mock/", include("comparison.mock_urls")),
    path("robots.txt", lambda r: HttpResponse("User-agent: *\nAllow: /mock/\nDisallow: /admin/\n", content_type="text/plain")),
]
