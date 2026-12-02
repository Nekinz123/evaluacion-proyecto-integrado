from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from nuamApp.models import Auditoria, CalificacionTributaria, DeclaracionJurada, Usuario


class UsuarioSerializer(serializers.ModelSerializer):
    contrasenia = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=False,
        min_length=6,
    )

    class Meta:
        model = Usuario
        fields = [
            "id",
            "nombre",
            "nombre_usuario",
            "contrasenia",
            "rol",
        ]

    def validate(self, attrs):
        if self.instance is None:
            if not attrs.get("contrasenia"):
                raise serializers.ValidationError(
                    {"contrasenia": "La contraseña es obligatoria"}
                )
        elif "contrasenia" in self.initial_data:
            raise serializers.ValidationError(
                {"contrasenia": "No se permite cambiar la contraseña"}
            )
        return attrs

    def create(self, validated_data):
        contrasenia = validated_data.pop("contrasenia")
        usuario = Usuario(**validated_data)
        usuario.set_password(contrasenia)
        usuario.save()
        return usuario

    def update(self, instance, validated_data):
        validated_data.pop("contrasenia", None)
        return super().update(instance, validated_data)


class RegistroSerializer(serializers.ModelSerializer):
    nombre_usuario = serializers.CharField(
        max_length=100,
        validators=[
            UniqueValidator(
                queryset=Usuario.objects.all(),
                message="Este nombre de usuario ya está en uso",
            )
        ],
    )
    contrasenia = serializers.CharField(
        write_only=True,
        allow_blank=False,
        min_length=6,
    )

    class Meta:
        model = Usuario
        fields = [
            "id",
            "nombre",
            "nombre_usuario",
            "contrasenia",
        ]
        read_only_fields = ["id"]

    def validate_nombre(self, nombre):
        nombre = nombre.strip()
        if not nombre:
            raise serializers.ValidationError("El nombre es obligatorio")
        return nombre

    def validate_nombre_usuario(self, nombre_usuario):
        nombre_usuario = nombre_usuario.strip()
        if not nombre_usuario:
            raise serializers.ValidationError("El nombre de usuario es obligatorio")
        return nombre_usuario

    def create(self, validated_data):
        contrasenia = validated_data.pop("contrasenia")
        usuario = Usuario(rol="CORREDOR", **validated_data)
        usuario.set_password(contrasenia)
        usuario.save()
        return usuario


class CalificacionSerializer(serializers.ModelSerializer):
    usuario_nombre = serializers.CharField(
        source="usuario.nombre_usuario",
        read_only=True,
    )
    usuario_id = serializers.PrimaryKeyRelatedField(
        queryset=Usuario.objects.all(),
        write_only=True,
        required=False,
    )

    class Meta:
        model = CalificacionTributaria
        fields = [
            "id",
            "codigo",
            "usuario",
            "usuario_nombre",
            "usuario_id",
            "emisor",
            "anio",
            "criterio",
            "valor",
        ]
        read_only_fields = ["id", "usuario"]

    def validate_codigo(self, codigo):
        codigo = codigo.strip()
        if not codigo:
            raise serializers.ValidationError("El código es obligatorio")
        if len(codigo) > 30:
            raise serializers.ValidationError("El código no puede superar 30 caracteres")
        return codigo

    def validate_anio(self, anio):
        if anio < 1990 or anio > 2100:
            raise serializers.ValidationError("El año debe estar entre 1990 y 2100")
        return anio

    def validate_valor(self, valor):
        if valor < 0:
            raise serializers.ValidationError("El valor no puede ser negativo")
        return valor

    def validate_emisor(self, emisor):
        emisor = emisor.strip()
        if not emisor:
            raise serializers.ValidationError("El emisor es obligatorio")
        if len(emisor) > 50:
            raise serializers.ValidationError("El emisor no puede superar 50 caracteres")
        return emisor

    def validate_usuario_id(self, usuario):
        if usuario.rol != "CORREDOR":
            raise serializers.ValidationError("El usuario destino debe ser corredor")
        return usuario


class DeclaracionSerializer(serializers.ModelSerializer):
    usuario_nombre = serializers.CharField(
        source="usuario.nombre_usuario",
        read_only=True,
    )
    usuario_id = serializers.PrimaryKeyRelatedField(
        queryset=Usuario.objects.all(),
        write_only=True,
        required=False,
    )

    class Meta:
        model = DeclaracionJurada
        fields = [
            "id",
            "usuario",
            "usuario_nombre",
            "usuario_id",
            "emisor",
            "anio",
        ]
        read_only_fields = ["id", "usuario"]

    def validate_anio(self, anio):
        if anio < 1990 or anio > 2100:
            raise serializers.ValidationError("El año debe estar entre 1990 y 2100")
        return anio

    def validate_emisor(self, emisor):
        emisor = emisor.strip()
        if not emisor:
            raise serializers.ValidationError("El emisor es obligatorio")
        if len(emisor) > 100:
            raise serializers.ValidationError("El emisor no puede superar 100 caracteres")
        return emisor

    def validate_usuario_id(self, usuario):
        if usuario.rol != "CORREDOR":
            raise serializers.ValidationError("El usuario destino debe ser corredor")
        return usuario


class AuditoriaSerializer(serializers.ModelSerializer):
    usuario_nombre = serializers.CharField(
        source="usuario.nombre_usuario",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Auditoria
        fields = [
            "id",
            "fecha",
            "usuario",
            "usuario_nombre",
            "nombre_usuario_intento",
            "accion",
            "entidad",
            "entidad_id",
            "detalle",
            "ip",
            "user_agent",
            "exitoso",
        ]
        read_only_fields = fields
