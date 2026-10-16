from rest_framework             import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.exceptions  import AuthenticationFailed

from nuamApp.views       import get_user
from nuamApp.models      import Usuario, CalificacionTributaria, DeclaracionJurada
from nuamApp.serializers import UsuarioSerializer, CalificacionSerializer, DeclaracionSerializer
from nuamApp.permissions import TokenValido, EsAdministrador


class UsuarioViewSet(viewsets.ModelViewSet):
    queryset = Usuario.objects.all()

    serializer_class   = UsuarioSerializer
    permission_classes = [EsAdministrador]


class CalificacionViewSet(viewsets.ModelViewSet):
    serializer_class   = CalificacionSerializer
    permission_classes = [TokenValido]

    def get_queryset(self):
        usuario = get_user(self.request)
        if usuario is None:
            return CalificacionTributaria.objects.none()

        if usuario.rol == "ADMIN":
            queryset= CalificacionTributaria.objects.all()

        else:
            queryset = CalificacionTributaria.objects.filter(usuario = usuario)

        emisor   = self.request.query_params.get("emisor")
        anio     = self.request.query_params.get("anio")
        criterio = self.request.query_params.get("criterio")

        if emisor:
            queryset = queryset.filter(emisor__icontains = emisor)
        if anio:
            queryset = queryset.filter(anio = anio)
        if criterio:
            queryset = queryset.filter(criterio = criterio)

        return queryset
    
    def perform_create(self, serializer):
        usuario = get_user(self.request)
        if usuario is None:
            raise AuthenticationFailed("Token inválido o inexistente")
        serializer.save(usuario = usuario)

    def perform_update(self, serializer):
        usuario = get_user(self.request)

        if usuario is None:
            raise AuthenticationFailed(
                "Token inválido o inexistente"
            )

        if usuario.rol != "CORREDOR":
            raise AuthenticationFailed(
                "Solo el corredor puede modificar sus calificaciones"
            )

        serializer.save()

class DeclaracionViewset(viewsets.ModelViewSet):
    serializer_class   = DeclaracionSerializer
    permission_classes = [TokenValido]

    def get_queryset(self):
        usuario = get_user(self.request)
        if usuario is None:
            return DeclaracionJurada.objects.none()

        if usuario.rol == "ADMIN":
            queryset= DeclaracionJurada.objects.all()

        else:
            queryset = DeclaracionJurada.objects.filter(usuario = usuario)

        emisor   = self.request.query_params.get("emisor")
        anio     = self.request.query_params.get("anio")

        if emisor:
            queryset = queryset.filter(emisor__icontains = emisor)
        if anio:
            queryset = queryset.filter(anio = anio)

        return queryset
    
    def perform_create(self, serializer):
        usuario = get_user(self.request)
        if usuario is None:
            raise AuthenticationFailed("Token inválido o inexistente")
        serializer.save(usuario = usuario)

    def perform_update(self, serializer):
        usuario = get_user(self.request)
        if usuario is None:
            raise AuthenticationFailed("Token inválido o inexistente")
        if usuario.rol != "CORREDOR":
            raise AuthenticationFailed("Solo el corredor puede modificar sus declaraciones")
        serializer.save()