from django.contrib import admin

# Register your models here.
from nuamApp.models import Usuario, CalificacionTributaria, DeclaracionJurada

admin.site.register(Usuario)
admin.site.register(CalificacionTributaria)
admin.site.register(DeclaracionJurada)