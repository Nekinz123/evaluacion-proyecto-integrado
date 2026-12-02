from django.db import IntegrityError
from django.utils.dateparse import parse_date
from rest_framework import viewsets
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, ValidationError
from rest_framework.response import Response

from nuamApp.audit import registrar_auditoria, snapshot
from nuamApp.models import Auditoria, CalificacionTributaria, DeclaracionJurada, Usuario
from nuamApp.permissions import EsAdministrador, TokenValido
from nuamApp.serializers import (
    AuditoriaSerializer,
    CalificacionSerializer,
    DeclaracionSerializer,
    UsuarioSerializer,
)
from nuamApp.views import get_user


class UsuarioViewSet(viewsets.ModelViewSet):
    queryset = Usuario.objects.all().order_by("id")
    serializer_class = UsuarioSerializer
    permission_classes = [EsAdministrador]

    def perform_create(self, serializer):
        administrador = get_user(self.request)
        usuario = serializer.save()
        registrar_auditoria(
            self.request,
            "CREAR",
            "Usuario",
            usuario.id,
            {"datos": snapshot(usuario, ["contrasenia", "token"])},
            usuario=administrador,
        )

    def perform_update(self, serializer):
        administrador = get_user(self.request)
        antes = snapshot(serializer.instance, ["contrasenia", "token"])
        nuevo_rol = serializer.validated_data.get("rol", serializer.instance.rol)

        if (
            serializer.instance.rol == "ADMIN"
            and nuevo_rol != "ADMIN"
            and Usuario.objects.filter(rol="ADMIN").count() <= 1
        ):
            raise ValidationError(
                {"rol": "No puedes quitar el rol al último administrador"}
            )

        usuario = serializer.save()
        registrar_auditoria(
            self.request,
            "ACTUALIZAR",
            "Usuario",
            usuario.id,
            {
                "antes": antes,
                "despues": snapshot(usuario, ["contrasenia", "token"]),
            },
            usuario=administrador,
        )

    def perform_destroy(self, instance):
        administrador = get_user(self.request)

        if instance.id == administrador.id:
            raise ValidationError({"error": "No puedes eliminar tu propio usuario"})

        if instance.rol == "ADMIN" and Usuario.objects.filter(rol="ADMIN").count() <= 1:
            raise ValidationError(
                {"error": "No puedes eliminar al último administrador"}
            )

        datos = snapshot(instance, ["contrasenia", "token"])
        entidad_id = instance.id
        instance.delete()
        registrar_auditoria(
            self.request,
            "ELIMINAR",
            "Usuario",
            entidad_id,
            {"datos": datos},
            usuario=administrador,
        )


class CalificacionViewSet(viewsets.ModelViewSet):
    serializer_class = CalificacionSerializer
    permission_classes = [TokenValido]

    def get_queryset(self):
        usuario = get_user(self.request)
        if usuario is None:
            return CalificacionTributaria.objects.none()

        if usuario.rol == "ADMIN":
            queryset = CalificacionTributaria.objects.select_related("usuario").all()
        else:
            queryset = CalificacionTributaria.objects.select_related("usuario").filter(
                usuario=usuario
            )

        emisor = self.request.query_params.get("emisor")
        anio = self.request.query_params.get("anio")
        criterio = self.request.query_params.get("criterio")

        if emisor:
            queryset = queryset.filter(emisor__icontains=emisor)
        if anio:
            queryset = queryset.filter(anio=anio)
        if criterio:
            queryset = queryset.filter(criterio=criterio)

        return queryset

    def _resolver_usuario(self, usuario, validated_data, instancia=None):
        destino = validated_data.pop("usuario_id", None)

        if usuario.rol != "ADMIN":
            if destino is not None:
                registrar_auditoria(
                    self.request,
                    "ACCESO_DENEGADO",
                    "CalificacionTributaria",
                    getattr(instancia, "id", ""),
                    {"motivo": "Un corredor no puede asignar el dueño del registro"},
                    usuario=usuario,
                    exitoso=False,
                )
                raise PermissionDenied("Solo un administrador puede asignar el dueño")
            return instancia.usuario if instancia else usuario

        if destino is not None:
            return destino
        return instancia.usuario if instancia else usuario

    def perform_create(self, serializer):
        usuario = get_user(self.request)
        if usuario is None:
            raise AuthenticationFailed("Token inválido o inexistente")

        destino = self._resolver_usuario(usuario, serializer.validated_data)
        calificacion = serializer.save(usuario=destino)
        registrar_auditoria(
            self.request,
            "CREAR",
            "CalificacionTributaria",
            calificacion.id,
            {"datos": snapshot(calificacion)},
            usuario=usuario,
        )

    def perform_update(self, serializer):
        usuario = get_user(self.request)
        if usuario is None:
            raise AuthenticationFailed("Token inválido o inexistente")

        instancia = serializer.instance
        antes = snapshot(instancia)
        destino = self._resolver_usuario(usuario, serializer.validated_data, instancia)
        calificacion = serializer.save(usuario=destino)
        registrar_auditoria(
            self.request,
            "ACTUALIZAR",
            "CalificacionTributaria",
            calificacion.id,
            {"antes": antes, "despues": snapshot(calificacion)},
            usuario=usuario,
        )

    def perform_destroy(self, instance):
        usuario = get_user(self.request)
        if usuario is None:
            raise AuthenticationFailed("Token inválido o inexistente")

        datos = snapshot(instance)
        entidad_id = instance.id
        instance.delete()
        registrar_auditoria(
            self.request,
            "ELIMINAR",
            "CalificacionTributaria",
            entidad_id,
            {"datos": datos},
            usuario=usuario,
        )

    def create(self, request, *args, **kwargs):
        try:
            return super().create(request, *args, **kwargs)
        except IntegrityError:
            return Response(
                {"error": "Ya existe una calificación con ese código para el usuario"},
                status=400,
            )

    def update(self, request, *args, **kwargs):
        try:
            return super().update(request, *args, **kwargs)
        except IntegrityError:
            return Response(
                {"error": "Ya existe una calificación con ese código para el usuario"},
                status=400,
            )


class DeclaracionViewset(viewsets.ModelViewSet):
    serializer_class = DeclaracionSerializer
    permission_classes = [TokenValido]

    def get_queryset(self):
        usuario = get_user(self.request)
        if usuario is None:
            return DeclaracionJurada.objects.none()

        if usuario.rol == "ADMIN":
            queryset = DeclaracionJurada.objects.select_related("usuario").all()
        else:
            queryset = DeclaracionJurada.objects.select_related("usuario").filter(
                usuario=usuario
            )

        emisor = self.request.query_params.get("emisor")
        anio = self.request.query_params.get("anio")

        if emisor:
            queryset = queryset.filter(emisor__icontains=emisor)
        if anio:
            queryset = queryset.filter(anio=anio)

        return queryset

    def _resolver_usuario(self, usuario, validated_data, instancia=None):
        destino = validated_data.pop("usuario_id", None)

        if usuario.rol != "ADMIN":
            if destino is not None:
                registrar_auditoria(
                    self.request,
                    "ACCESO_DENEGADO",
                    "DeclaracionJurada",
                    getattr(instancia, "id", ""),
                    {"motivo": "Un corredor no puede asignar el dueño del registro"},
                    usuario=usuario,
                    exitoso=False,
                )
                raise PermissionDenied("Solo un administrador puede asignar el dueño")
            return instancia.usuario if instancia else usuario

        if destino is not None:
            return destino
        return instancia.usuario if instancia else usuario

    def perform_create(self, serializer):
        usuario = get_user(self.request)
        if usuario is None:
            raise AuthenticationFailed("Token inválido o inexistente")

        destino = self._resolver_usuario(usuario, serializer.validated_data)
        declaracion = serializer.save(usuario=destino)
        registrar_auditoria(
            self.request,
            "CREAR",
            "DeclaracionJurada",
            declaracion.id,
            {"datos": snapshot(declaracion)},
            usuario=usuario,
        )

    def perform_update(self, serializer):
        usuario = get_user(self.request)
        if usuario is None:
            raise AuthenticationFailed("Token inválido o inexistente")

        instancia = serializer.instance
        antes = snapshot(instancia)
        destino = self._resolver_usuario(usuario, serializer.validated_data, instancia)
        declaracion = serializer.save(usuario=destino)
        registrar_auditoria(
            self.request,
            "ACTUALIZAR",
            "DeclaracionJurada",
            declaracion.id,
            {"antes": antes, "despues": snapshot(declaracion)},
            usuario=usuario,
        )

    def perform_destroy(self, instance):
        usuario = get_user(self.request)
        if usuario is None:
            raise AuthenticationFailed("Token inválido o inexistente")

        datos = snapshot(instance)
        entidad_id = instance.id
        instance.delete()
        registrar_auditoria(
            self.request,
            "ELIMINAR",
            "DeclaracionJurada",
            entidad_id,
            {"datos": datos},
            usuario=usuario,
        )


class AuditoriaViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditoriaSerializer
    permission_classes = [EsAdministrador]

    def get_queryset(self):
        queryset = Auditoria.objects.select_related("usuario").all()

        accion = self.request.query_params.get("accion")
        entidad = self.request.query_params.get("entidad")
        usuario = self.request.query_params.get("usuario")
        desde = self.request.query_params.get("desde")
        hasta = self.request.query_params.get("hasta")
        exitoso = self.request.query_params.get("exitoso")

        if accion:
            queryset = queryset.filter(accion=accion)
        if entidad:
            queryset = queryset.filter(entidad__icontains=entidad)
        if usuario:
            try:
                queryset = queryset.filter(usuario_id=int(usuario))
            except (TypeError, ValueError):
                return queryset.none()
        if desde:
            fecha_desde = parse_date(desde)
            if fecha_desde is None:
                return queryset.none()
            queryset = queryset.filter(fecha__date__gte=fecha_desde)
        if hasta:
            fecha_hasta = parse_date(hasta)
            if fecha_hasta is None:
                return queryset.none()
            queryset = queryset.filter(fecha__date__lte=fecha_hasta)
        if exitoso in ("true", "false"):
            queryset = queryset.filter(exitoso=exitoso == "true")

        return queryset
