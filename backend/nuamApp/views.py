import secrets
import csv
from decimal   import Decimal, InvalidOperation
from django.db import transaction

from rest_framework.exceptions  import AuthenticationFailed
from rest_framework.response    import Response
from rest_framework.decorators  import api_view, parser_classes, permission_classes
from rest_framework.parsers     import MultiPartParser

from nuamApp.models      import Usuario, CalificacionTributaria
from nuamApp.serializers import CalificacionSerializer
from nuamApp.permissions import EsCorredor

@api_view(["POST"])
def login(request):
    nombre_usuario = request.data.get("nombre_usuario")
    contrasenia    = request.data.get("contrasenia")

    if not nombre_usuario or not contrasenia:
        return Response(
            {"error": "Debes ingresar el usuario y la contraseña"},
            status = 400
        )

    try:
        usuario = Usuario.objects.get(nombre_usuario=nombre_usuario)
    except Usuario.DoesNotExist:
        return Response(
            {"error": "Usuario o contraseña incorrectos"},
            status = 401
        )

    if not usuario.check_password(contrasenia):
        return Response(
            {"error": "Usuario o contraseña incorrectos"},
            status = 401
        )

    token = secrets.token_hex(32)
    usuario.token = token
    usuario.save()
    return Response(
        {
            "token": token,
            "usuario": {
                "id": usuario.id,
                "nombre": usuario.nombre,
                "nombre_usuario": usuario.nombre_usuario,
                "rol": usuario.rol
            }
        }
    )

@api_view(["POST"])
def logout(request):
    token = request.data.get("token")
    if not token:
        return Response(
            {"error": "Token requerido"},
            status = 400 
        )
    try:
        usuario = Usuario.objects.get(token = token)
    except Usuario.DoesNotExist:
        return Response(
            {"error": "Token inválido"},
            status = 401
        )

    usuario.token = None
    usuario.save()

    return Response(
        {"mensaje": "Sesión cerrada"}
    )

def get_user(request):
    token = request.headers.get("Authorization")
    if not token:
        return None
    try:
        usuario = Usuario.objects.get(token = token)
        return usuario
    except Usuario.DoesNotExist:
        return None

@api_view(["GET"])
def me(request):
    usuario = get_user(request)

    if usuario is None:
        return Response(
            {"error": "No autenticado"},
            status = 401
        )

    return Response(
        {
            "id": usuario.id,
            "nombre": usuario.nombre,
            "nombre_usuario": usuario.nombre_usuario,
            "rol": usuario.rol
        }
    )

@api_view(["POST"])
@permission_classes([EsCorredor])
@parser_classes([MultiPartParser])
def bulk_data_import(request):

    usuario = get_user(request)
    if usuario is None:
        raise AuthenticationFailed("Token inválido o inexistente")

    if usuario.rol != "CORREDOR":
        return Response(
            {"error": "Solo un corredor puede realizar cargas masivas"},
            status = 403
        )

    archivo = request.FILES.get("archivo")

    if archivo is None:
        return Response(
            {"error": "Debes enviar un archivo"},
            status = 400
        )
    
    try:
        archivo_texto = archivo.read().decode("utf-8")

        filas = csv.DictReader(archivo_texto.splitlines())
        columnas_requeridas = {
            "ID",
            "Emisor",
            "Año",
            "Criterio",
            "Valor"

        }

        if not columnas_requeridas.issubset(filas.fieldnames or []):
            return Response(
                {"error": "El archivo debe contener las columnas: ID, Emisor, Año, Criterio, Valor"},
                status = 400
            )
        
        registros = []

        for numero_fila, fila in enumerate(filas, start=2):
            codigo      = fila["ID"].strip()
            emisor      = fila["Emisor"].strip()
            anio_texto  = fila["Año"].strip()
            criterio    = fila["Criterio"].strip().upper()
            valor_texto = fila["Valor"].strip()

            if not codigo:
                return Response(
                    {"error": f"Fila {numero_fila}: El ID es obligatorio"},
                    status = 400
                )

            if not emisor:
                return Response(
                    {"error": f"Fila {numero_fila}: El emisor es obligatorio"},
                    status = 400
                )

            if not anio_texto:
                return Response(
                    {"error": f"Fila {numero_fila}: El año es obligatorio"},
                    status = 400
                )

            if criterio not in ["MONTO", "FACTOR"]:
                return Response(
                    {"error": f"Fila {numero_fila}: El criterio debe ser MONTO o FACTOR"},
                    status = 400
                )

            if not valor_texto:
                return Response(
                    {"error": f"Fila {numero_fila}: El valor es obligatorio"},
                    status = 400
                )

            try:
                anio = int(anio_texto)
            except ValueError:
                return Response(
                    {"error": f"Fila {numero_fila}: El año debe ser un número"},
                    status = 400
                )

            try:
                valor = Decimal(valor_texto)
            except InvalidOperation:
                return Response(
                    {"error": "Fila {numero_fila}: "    "el valor debe ser numérico"},
                    status = 400
                )

            if anio < 2000 or anio > 2100:
                return Response(
                    {"error": f"Fila {numero_fila}: El año debe estar entre 2000 y 2100"},
                    status = 400
                )

            if valor < 0:
                return Response(
                    {"error": f"Fila {numero_fila}: El valor no puede ser negativo"},
                    status = 400
                )

            registros.append(
                {
                    "codigo": codigo,
                    "emisor": emisor,
                    "anio": anio,
                    "criterio": criterio,
                    "valor": valor
                }
            )


        with transaction.atomic():
            for registro in registros:
                CalificacionTributaria.objects.update_or_create(
                    usuario = usuario,
                    codigo = registro["codigo"],
                    defaults = {
                        "emisor": registro["emisor"],
                        "anio": registro["anio"],
                        "criterio": registro["criterio"],
                        "valor"   : registro["valor"]
                    }
                )

        return Response(
            {"mensaje": "Carga realizada correctamente", "registros": len(registros)}
        )
    
    except UnicodeDecodeError:
        return Response(
            {"error": "El archivo debe utilizar codificación UTF-8"},
            status = 400
        )