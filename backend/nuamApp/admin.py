from django import forms
from django.contrib import admin

from nuamApp.models import Auditoria, CalificacionTributaria, DeclaracionJurada, Usuario


class UsuarioCreateAdminForm(forms.ModelForm):
    contrasenia = forms.CharField(
        widget=forms.PasswordInput,
        label="Contraseña",
        min_length=6,
    )

    class Meta:
        model = Usuario
        fields = ("nombre", "nombre_usuario", "contrasenia", "rol")

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.set_password(self.cleaned_data["contrasenia"])
        if commit:
            usuario.save()
        return usuario


class UsuarioChangeAdminForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ("nombre", "nombre_usuario", "rol")


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "nombre_usuario", "rol")
    list_filter = ("rol",)
    search_fields = ("nombre", "nombre_usuario")

    def get_form(self, request, obj=None, **kwargs):
        if obj is None:
            kwargs["form"] = UsuarioCreateAdminForm
        else:
            kwargs["form"] = UsuarioChangeAdminForm
        return super().get_form(request, obj, **kwargs)


@admin.register(CalificacionTributaria)
class CalificacionAdmin(admin.ModelAdmin):
    list_display = ("id", "codigo", "emisor", "anio", "criterio", "valor", "usuario")
    list_filter = ("criterio", "anio")
    search_fields = ("codigo", "emisor", "usuario__nombre_usuario")


@admin.register(DeclaracionJurada)
class DeclaracionAdmin(admin.ModelAdmin):
    list_display = ("id", "emisor", "anio", "usuario")
    list_filter = ("anio",)
    search_fields = ("emisor", "usuario__nombre_usuario")


@admin.register(Auditoria)
class AuditoriaAdmin(admin.ModelAdmin):
    list_display = (
        "fecha",
        "accion",
        "entidad",
        "entidad_id",
        "usuario",
        "nombre_usuario_intento",
        "ip",
        "exitoso",
    )
    list_filter = ("accion", "entidad", "exitoso")
    search_fields = (
        "nombre_usuario_intento",
        "usuario__nombre_usuario",
        "entidad_id",
    )
    date_hierarchy = "fecha"
    readonly_fields = (
        "fecha",
        "usuario",
        "nombre_usuario_intento",
        "accion",
        "entidad",
        "entidad_id",
        "detalle",
        "ip",
        "user_agent",
        "exitoso",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
