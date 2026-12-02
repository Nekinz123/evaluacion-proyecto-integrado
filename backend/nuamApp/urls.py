from rest_framework.routers import DefaultRouter
from nuamApp.viewsets import (
    AuditoriaViewSet,
    CalificacionViewSet,
    DeclaracionViewset,
    UsuarioViewSet,
)
from nuamApp.views import bulk_data_import, health, login, logout, me, registro
from django.urls import path

router = DefaultRouter()

router.register(
    "usuarios",
    UsuarioViewSet,
    "usuarios"
)

router.register(
    "calificaciones",
    CalificacionViewSet,
    "calificaciones-tributarias"
)

router.register(
    "declaraciones",
    DeclaracionViewset,
    "declaraciones-juradas"
)

router.register(
    "auditoria",
    AuditoriaViewSet,
    "auditoria"
)

urlpatterns = router.urls

urlpatterns += [
    path("login/", login),
    path("registro/", registro),
    path("logout/", logout),
    path("me/", me),
    path("carga/", bulk_data_import),
    path("health/", health),
]