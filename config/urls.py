from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    # Đường dẫn không phải bảo mật, nhưng nên đổi khỏi "admin/" khi deploy.
    path("admin/", admin.site.urls),
    path("", include("memories.urls")),
]
