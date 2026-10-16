from rest_framework.routers import DefaultRouter
from nuamApp.viewsets import UsuarioViewSet, CalificacionViewSet, DeclaracionViewset
from nuamApp.views import login, logout, me, bulk_data_import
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

urlpatterns = router.urls

urlpatterns += [
    path("login/", login),
    path("logout/", logout),
    path("me/", me),
    path("carga/", bulk_data_import)
]