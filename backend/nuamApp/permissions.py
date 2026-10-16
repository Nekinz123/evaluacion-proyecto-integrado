from rest_framework.permissions import BasePermission

from nuamApp.models import Usuario

class TokenValido(BasePermission):
    def has_permission(self, request, view):
        token = request.headers.get("Authorization")
        if not token:
            return False
        return Usuario.objects.filter(token = token).exists()

class EsAdministrador(BasePermission):
    def has_permission(self, request, view):
        token = request.headers.get("Authorization")
        if not token:
            return False

        try:
            usuario = Usuario.objects.get(token = token)
        except Usuario.DoesNotExist:
            return False
        return usuario.rol == "ADMIN"

class EsCorredor(BasePermission):
    def has_permission(self, request, view):
        token = request.headers.get("Authorization")
        if not token:
            return False

        try:
            usuario = Usuario.objects.get(token = token)
        except Usuario.DoesNotExist:
            return False
        return usuario.rol == "CORREDOR"