import logging
from datetime import date, datetime
from decimal import Decimal

from nuamApp.models import Auditoria

logger = logging.getLogger(__name__)


def obtener_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def snapshot(instance, excluir=None):
    excluir = set(excluir or [])
    datos = {}
    for field in instance._meta.fields:
        if field.name in excluir:
            continue
        valor = getattr(instance, field.name)
        if isinstance(valor, Decimal):
            valor = str(valor)
        elif isinstance(valor, (datetime, date)):
            valor = valor.isoformat()
        elif hasattr(valor, 'pk'):
            valor = valor.pk
        datos[field.name] = valor
    return datos


def registrar_auditoria(
    request,
    accion,
    entidad='',
    entidad_id='',
    detalle=None,
    usuario=None,
    exitoso=True,
    nombre_usuario_intento='',
):
    try:
        Auditoria.objects.create(
            usuario=usuario,
            nombre_usuario_intento=nombre_usuario_intento or '',
            accion=accion,
            entidad=entidad,
            entidad_id=str(entidad_id or ''),
            detalle=detalle or {},
            ip=obtener_ip(request),
            user_agent=(request.META.get('HTTP_USER_AGENT') or '')[:255],
            exitoso=exitoso,
        )
    except Exception:
        logger.exception('No se pudo registrar la auditoría')
