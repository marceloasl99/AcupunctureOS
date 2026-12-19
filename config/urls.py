import os

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("core.urls")),
    path("pacientes/", include("pacientes.urls")),
    path("agenda/", include("agenda.urls")),
    path("prontuario/", include("prontuario.urls")),
    path("comunicacao/", include("comunicacao.urls")),
    path("financeiro/", include("financeiro.urls")),
    path("fiscal/", include("fiscal.urls")),
    path("estoque/", include("estoque.urls")),
]

if os.environ.get("DEBUG") == "1":
    from django.conf import settings
    from django.conf.urls.static import static

    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
