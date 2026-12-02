from django.db import models
from django.contrib.auth.hashers import make_password, check_password

# Create your models here.
class Usuario(models.Model):
    ROLES = [
        ('ADMIN', 'Administrador'),
        ('CORREDOR', 'Corredor')
    ]

    nombre           = models.CharField(max_length = 100)
    nombre_usuario   = models.CharField(max_length = 100, unique = True)
    contrasenia      = models.CharField(max_length = 100)
    rol              = models.CharField(max_length = 20, choices = ROLES)
    token            = models.CharField(max_length = 200, null = True, blank = True)

    def set_password(self, contrasenia):
        self.contrasenia = make_password(contrasenia)

    def check_password(self, contrasenia):
        return check_password(contrasenia, self.contrasenia)

    def __str__(self):
        return f"{self.nombre_usuario}"

class CalificacionTributaria(models.Model):
    FILTROS = [
        ("MONTO", "Monto"), 
        ("FACTOR", "Factor")
    ]

    codigo   = models.CharField(max_length = 30, default = 'CT-1')
    emisor   = models.CharField(max_length = 50) 
    anio     = models.IntegerField()
    criterio = models.CharField(max_length = 20, choices = FILTROS)
    valor    = models.DecimalField(max_digits = 12, decimal_places = 2)

    usuario = models.ForeignKey(
        Usuario,
        on_delete = models.CASCADE
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields = ["usuario", "codigo"],
                name = "codigo_unico_usuario"
            )
        ]

    def __str__(self):
        return f"{self.codigo} - {self.emisor}"

class DeclaracionJurada(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete = models.CASCADE)
    emisor  = models.CharField(max_length = 100)
    anio    = models.IntegerField()

    def __str__(self):
        return f"{self.emisor} - {self.anio}"

class Auditoria(models.Model):
    ACCIONES = [
        ('LOGIN', 'Inicio de sesión'),
        ('LOGIN_FALLIDO', 'Inicio de sesión fallido'),
        ('LOGOUT', 'Cierre de sesión'),
        ('CREAR', 'Crear'),
        ('ACTUALIZAR', 'Actualizar'),
        ('ELIMINAR', 'Eliminar'),
        ('IMPORTAR', 'Importar'),
        ('ACCESO_DENEGADO', 'Acceso denegado'),
    ]

    fecha = models.DateTimeField(auto_now_add=True, db_index=True)
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='auditorias'
    )
    nombre_usuario_intento = models.CharField(max_length=100, blank=True)
    accion = models.CharField(max_length=20, choices=ACCIONES, db_index=True)
    entidad = models.CharField(max_length=50, blank=True)
    entidad_id = models.CharField(max_length=50, blank=True)
    detalle = models.JSONField(default=dict, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    exitoso = models.BooleanField(default=True)

    class Meta:
        ordering = ['-fecha']
        indexes = [
            models.Index(fields=['usuario', 'fecha']),
            models.Index(fields=['accion', 'fecha']),
        ]

    def __str__(self):
        return f"{self.fecha} - {self.accion} - {self.entidad}"