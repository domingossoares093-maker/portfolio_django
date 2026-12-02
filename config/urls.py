from django.conf import settings
from django.contrib import admin
from django.urls import path, include, re_path
from django.views.static import serve

urlpatterns = [
    path('django-admin/', admin.site.urls),          # Admin Django padraun (opsionál)
    path('admin/', include('dashboard.urls')),       # Painel admin portfolio (hanesan PHP admin/)
    path('', include('core.urls')),
    # Ficheiru upload (foto, CV, projetu) — serve iha servidor lokál
    re_path(r'^uploads/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]
