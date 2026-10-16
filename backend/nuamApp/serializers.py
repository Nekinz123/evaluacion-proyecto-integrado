from rest_framework import serializers
from nuamApp.models import Usuario, CalificacionTributaria, DeclaracionJurada

class UsuarioSerializer(serializers.ModelSerializer):

    contrasenia = serializers.CharField(write_only = True)

    class Meta:
        model = Usuario
        fields = [
            "id",
            "nombre",
            "nombre_usuario",
            'contrasenia',
            "rol"
        ]

    def create(self, validated_data):
        contrasenia = validated_data.pop('contrasenia')
        usuario = Usuario(**validated_data)
        usuario.set_password(contrasenia)
        usuario.save()
        return usuario

class CalificacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CalificacionTributaria
        fields = [
            "id",
            "codigo",
            "usuario",
            "emisor",
            "anio",
            "criterio",
            "valor"
        ]

        read_only_fields = ["id", "usuario"]

        def validate_codigo(self, codigo):
            codigo = codigo.strip()
            if not codigo:
                raise serializers.ValidationError("El código es obligatorio")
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
            if not emisor.strip():
                raise serializers.ValidationError("El emisor es obligatorio")
            return emisor.strip()

class DeclaracionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeclaracionJurada
        fields = [
            "id",
            "usuario",
            "emisor",
            "anio"
        ]

        read_only_fields = ["id", "usuario"]

    def validate_anio(self, anio):
        if anio < 1990 or anio > 2100:
            raise serializers.ValidationError("El año debe estar entre 1990 y 2100")
        return anio

    def validate_emisor(self, emisor):
        if not emisor.strip():
            raise serializers.ValidationError("El emisor es obligatorio")
        return emisor.strip()