import csv
import io
import re
import secrets
import unicodedata
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from nuamApp.audit import registrar_auditoria
from nuamApp.models import CalificacionTributaria, Usuario
from nuamApp.permissions import TokenValido
from nuamApp.serializers import RegistroSerializer

MAX_ARCHIVO_BYTES = 10 * 1024 * 1024
MAX_FILAS = 20000
COLUMNAS_REQUERIDAS = {"id", "emisor", "anio", "criterio", "valor"}
ALIAS_COLUMNAS = {
    "ano": "anio",
    "año": "anio",
    "anio": "anio",
    "id": "id",
    "emisor": "emisor",
    "criterio": "criterio",
    "valor": "valor",
}


class ErrorCarga(Exception):
    pass


def normalizar_encabezado(valor):
    valor = (valor or "").strip().lstrip("\ufeff")
    valor = (
        unicodedata.normalize("NFKD", valor)
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    return ALIAS_COLUMNAS.get(valor.strip().lower(), valor.strip().lower())


def parsear_decimal(texto):
    limpio = texto.strip().replace(" ", "").replace("$", "")
    limpio = re.sub(r"[^0-9,.\-]", "", limpio)

    if not limpio or limpio in ("-", ".", ","):
        raise ErrorCarga("el valor debe ser numérico")

    if "." in limpio and "," in limpio:
        if limpio.rfind(".") > limpio.rfind(","):
            limpio = limpio.replace(",", "")
        else:
            limpio = limpio.replace(".", "").replace(",", ".")
    elif "," in limpio:
        if limpio.count(",") > 1:
            limpio = limpio.replace(",", "")
        else:
            limpio = limpio.replace(",", ".")
    elif "." in limpio and limpio.count(".") > 1:
        limpio = limpio.replace(".", "")

    try:
        return Decimal(limpio)
    except InvalidOperation:
        raise ErrorCarga("el valor debe ser numérico")


def leer_archivo_csv(archivo):
    if archivo is None:
        raise ErrorCarga("Debes enviar un archivo")

    if archivo.size and archivo.size > MAX_ARCHIVO_BYTES:
        raise ErrorCarga("El archivo no puede superar 10 MB")

    contenido = archivo.read()
    if len(contenido) > MAX_ARCHIVO_BYTES:
        raise ErrorCarga("El archivo no puede superar 10 MB")

    texto = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            texto = contenido.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if texto is None or not texto.strip():
        raise ErrorCarga("El archivo está vacío o no se pudo leer")

    return texto


def parsear_registros(texto):
    muestra = texto[:4096]
    try:
        dialecto = csv.Sniffer().sniff(muestra, delimiters=",;")
        delimitador = dialecto.delimiter
    except csv.Error:
        delimitador = ";" if muestra.count(";") > muestra.count(",") else ","

    try:
        lector = csv.DictReader(io.StringIO(texto), delimiter=delimitador)
    except csv.Error as exc:
        raise ErrorCarga(f"No se pudo leer el CSV: {exc}")

    if not lector.fieldnames:
        raise ErrorCarga("El archivo no contiene encabezados")

    encabezados = {}
    for original in lector.fieldnames:
        encabezados[original] = normalizar_encabezado(original)

    faltantes = COLUMNAS_REQUERIDAS - set(encabezados.values())
    if faltantes:
        raise ErrorCarga(
            "El archivo debe contener las columnas: ID, Emisor, Año, Criterio, Valor"
        )

    registros = []

    for numero_fila, fila in enumerate(lector, start=2):
        fila_normalizada = {}
        for original, normalizada in encabezados.items():
            fila_normalizada[normalizada] = (fila.get(original) or "").strip()

        if not any(fila_normalizada.values()):
            continue

        if len(registros) >= MAX_FILAS:
            raise ErrorCarga(f"El archivo no puede superar {MAX_FILAS} registros")

        codigo = fila_normalizada.get("id", "")
        emisor = fila_normalizada.get("emisor", "")
        anio_texto = fila_normalizada.get("anio", "")
        criterio = fila_normalizada.get("criterio", "").upper()
        valor_texto = fila_normalizada.get("valor", "")

        if not codigo:
            raise ErrorCarga(f"Fila {numero_fila}: El ID es obligatorio")
        if len(codigo) > 30:
            raise ErrorCarga(f"Fila {numero_fila}: El ID no puede superar 30 caracteres")
        if not emisor:
            raise ErrorCarga(f"Fila {numero_fila}: El emisor es obligatorio")
        if len(emisor) > 50:
            raise ErrorCarga(
                f"Fila {numero_fila}: El emisor no puede superar 50 caracteres"
            )
        if not anio_texto:
            raise ErrorCarga(f"Fila {numero_fila}: El año es obligatorio")
        if criterio not in ("MONTO", "FACTOR"):
            raise ErrorCarga(
                f"Fila {numero_fila}: El criterio debe ser MONTO o FACTOR"
            )
        if not valor_texto:
            raise ErrorCarga(f"Fila {numero_fila}: El valor es obligatorio")

        try:
            anio = int(anio_texto)
        except ValueError:
            raise ErrorCarga(f"Fila {numero_fila}: El año debe ser un número")

        if anio < 1990 or anio > 2100:
            raise ErrorCarga(
                f"Fila {numero_fila}: El año debe estar entre 1990 y 2100"
            )

        try:
            valor = parsear_decimal(valor_texto)
        except ErrorCarga as exc:
            raise ErrorCarga(f"Fila {numero_fila}: {exc}")

        if valor < 0:
            raise ErrorCarga(f"Fila {numero_fila}: El valor no puede ser negativo")

        tupla = valor.as_tuple()
        digitos_enteros = len(tupla.digits) + max(tupla.exponent, 0)
        if digitos_enteros > 12:
            raise ErrorCarga(
                f"Fila {numero_fila}: El valor admite máximo 12 dígitos"
            )
        if tupla.exponent < -2:
            raise ErrorCarga(
                f"Fila {numero_fila}: El valor admite máximo 2 decimales"
            )

        registros.append(
            {
                "codigo": codigo,
                "emisor": emisor,
                "anio": anio,
                "criterio": criterio,
                "valor": valor,
            }
        )

    if not registros:
        raise ErrorCarga("El archivo no contiene registros para importar")

    return registros


@api_view(["POST"])
def login(request):
    nombre_usuario = request.data.get("nombre_usuario")
    contrasenia = request.data.get("contrasenia")

    if not nombre_usuario or not contrasenia:
        registrar_auditoria(
            request,
            "LOGIN_FALLIDO",
            "Usuario",
            detalle={"motivo": "Credenciales incompletas"},
            nombre_usuario_intento=nombre_usuario or "",
            exitoso=False,
        )
        return Response(
            {"error": "Debes ingresar el usuario y la contraseña"},
            status=400,
        )

    try:
        usuario = Usuario.objects.get(nombre_usuario=nombre_usuario)
    except Usuario.DoesNotExist:
        registrar_auditoria(
            request,
            "LOGIN_FALLIDO",
            "Usuario",
            detalle={"motivo": "Usuario inexistente"},
            nombre_usuario_intento=nombre_usuario,
            exitoso=False,
        )
        return Response(
            {"error": "Usuario o contraseña incorrectos"},
            status=401,
        )

    if not usuario.check_password(contrasenia):
        registrar_auditoria(
            request,
            "LOGIN_FALLIDO",
            "Usuario",
            usuario.id,
            {"motivo": "Contraseña incorrecta"},
            nombre_usuario_intento=nombre_usuario,
            exitoso=False,
        )
        return Response(
            {"error": "Usuario o contraseña incorrectos"},
            status=401,
        )

    token = secrets.token_hex(32)
    usuario.token = token
    usuario.save(update_fields=["token"])
    registrar_auditoria(
        request,
        "LOGIN",
        "Usuario",
        usuario.id,
        {"rol": usuario.rol},
        usuario=usuario,
    )
    return Response(
        {
            "token": token,
            "usuario": {
                "id": usuario.id,
                "nombre": usuario.nombre,
                "nombre_usuario": usuario.nombre_usuario,
                "rol": usuario.rol,
            },
        }
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def registro(request):
    serializer = RegistroSerializer(data=request.data)

    if not serializer.is_valid():
        registrar_auditoria(
            request,
            "CREAR",
            "Usuario",
            detalle={
                "origen": "registro_publico",
                "error": "Datos de registro inválidos",
            },
            nombre_usuario_intento=request.data.get("nombre_usuario", ""),
            exitoso=False,
        )
        return Response(serializer.errors, status=400)

    try:
        usuario = serializer.save()
    except IntegrityError:
        registrar_auditoria(
            request,
            "CREAR",
            "Usuario",
            detalle={
                "origen": "registro_publico",
                "error": "Nombre de usuario duplicado",
            },
            nombre_usuario_intento=request.data.get("nombre_usuario", ""),
            exitoso=False,
        )
        return Response(
            {"nombre_usuario": ["Este nombre de usuario ya está en uso"]},
            status=400,
        )

    token = secrets.token_hex(32)
    usuario.token = token
    usuario.save(update_fields=["token"])

    registrar_auditoria(
        request,
        "CREAR",
        "Usuario",
        usuario.id,
        {"origen": "registro_publico", "rol": usuario.rol},
        usuario=usuario,
    )

    return Response(
        {
            "token": token,
            "usuario": {
                "id": usuario.id,
                "nombre": usuario.nombre,
                "nombre_usuario": usuario.nombre_usuario,
                "rol": usuario.rol,
            },
        },
        status=201,
    )


@api_view(["POST"])
def logout(request):
    token = request.data.get("token") or request.headers.get("Authorization")
    if not token:
        return Response({"error": "Token requerido"}, status=400)

    token = token.strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()

    try:
        usuario = Usuario.objects.get(token=token)
    except Usuario.DoesNotExist:
        return Response({"error": "Token inválido"}, status=401)

    usuario.token = None
    usuario.save(update_fields=["token"])
    registrar_auditoria(
        request,
        "LOGOUT",
        "Usuario",
        usuario.id,
        usuario=usuario,
    )

    return Response({"mensaje": "Sesión cerrada"})


def get_user(request):
    token = request.headers.get("Authorization")
    if not token:
        return None

    token = token.strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()

    try:
        return Usuario.objects.get(token=token)
    except Usuario.DoesNotExist:
        return None


@api_view(["GET"])
def me(request):
    usuario = get_user(request)

    if usuario is None:
        return Response({"error": "No autenticado"}, status=401)

    return Response(
        {
            "id": usuario.id,
            "nombre": usuario.nombre,
            "nombre_usuario": usuario.nombre_usuario,
            "rol": usuario.rol,
        }
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok"})


@api_view(["POST"])
@permission_classes([TokenValido])
@parser_classes([MultiPartParser])
def bulk_data_import(request):
    usuario = get_user(request)
    if usuario is None:
        raise AuthenticationFailed("Token inválido o inexistente")

    archivo = request.FILES.get("archivo")
    destino = usuario

    if usuario.rol == "ADMIN":
        usuario_id = request.data.get("usuario_id")
        if usuario_id:
            try:
                destino = Usuario.objects.get(pk=usuario_id, rol="CORREDOR")
            except (Usuario.DoesNotExist, ValueError):
                return Response(
                    {"error": "El usuario destino no existe o no es corredor"},
                    status=400,
                )

    try:
        texto = leer_archivo_csv(archivo)
        registros = parsear_registros(texto)

        creados = 0
        actualizados = 0

        with transaction.atomic():
            for registro in registros:
                _, creado = CalificacionTributaria.objects.update_or_create(
                    usuario=destino,
                    codigo=registro["codigo"],
                    defaults={
                        "emisor": registro["emisor"],
                        "anio": registro["anio"],
                        "criterio": registro["criterio"],
                        "valor": registro["valor"],
                    },
                )
                if creado:
                    creados += 1
                else:
                    actualizados += 1

        registrar_auditoria(
            request,
            "IMPORTAR",
            "CalificacionTributaria",
            detalle={
                "archivo": getattr(archivo, "name", ""),
                "registros": len(registros),
                "creados": creados,
                "actualizados": actualizados,
                "usuario_destino": destino.id,
            },
            usuario=usuario,
        )

        return Response(
            {
                "mensaje": "Carga realizada correctamente",
                "registros": len(registros),
                "creados": creados,
                "actualizados": actualizados,
            }
        )

    except ErrorCarga as exc:
        registrar_auditoria(
            request,
            "IMPORTAR",
            "CalificacionTributaria",
            detalle={
                "archivo": getattr(archivo, "name", ""),
                "error": str(exc),
            },
            usuario=usuario,
            exitoso=False,
        )
        return Response({"error": str(exc)}, status=400)
    except IntegrityError:
        registrar_auditoria(
            request,
            "IMPORTAR",
            "CalificacionTributaria",
            detalle={
                "archivo": getattr(archivo, "name", ""),
                "error": "Conflicto de datos al importar",
            },
            usuario=usuario,
            exitoso=False,
        )
        return Response(
            {"error": "No se pudo importar por un conflicto de datos"},
            status=400,
        )
