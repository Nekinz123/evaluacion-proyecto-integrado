from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from nuamApp.models import Auditoria, CalificacionTributaria, DeclaracionJurada, Usuario


class BaseApiTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = Usuario.objects.create(
            nombre="Administrador",
            nombre_usuario="admin",
            rol="ADMIN",
            token="token-admin",
        )
        self.admin.set_password("admin123")
        self.admin.save()

        self.corredor = Usuario.objects.create(
            nombre="Corredor Uno",
            nombre_usuario="corredor1",
            rol="CORREDOR",
            token="token-corredor1",
        )
        self.corredor.set_password("corredor123")
        self.corredor.save()

        self.otro = Usuario.objects.create(
            nombre="Corredor Dos",
            nombre_usuario="corredor2",
            rol="CORREDOR",
            token="token-corredor2",
        )
        self.otro.set_password("corredor123")
        self.otro.save()

    def auth(self, usuario):
        self.client.credentials(HTTP_AUTHORIZATION=usuario.token)


class LoginTests(BaseApiTest):
    def test_login_correcto_crea_auditoria(self):
        response = self.client.post(
            "/api/login/",
            {"nombre_usuario": "admin", "contrasenia": "admin123"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.data)
        self.assertTrue(
            Auditoria.objects.filter(accion="LOGIN", usuario=self.admin).exists()
        )

    def test_login_incorrecto_crea_auditoria_fallida(self):
        response = self.client.post(
            "/api/login/",
            {"nombre_usuario": "admin", "contrasenia": "incorrecta"},
            format="json",
        )

        self.assertEqual(response.status_code, 401)
        self.assertTrue(
            Auditoria.objects.filter(
                accion="LOGIN_FALLIDO",
                nombre_usuario_intento="admin",
                exitoso=False,
            ).exists()
        )


class RegistroTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_registro_publico_crea_corredor_y_permite_login(self):
        response = self.client.post(
            "/api/registro/",
            {
                "nombre": "Nuevo Corredor",
                "nombre_usuario": "nuevo",
                "contrasenia": "clave123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertIn("token", response.data)
        usuario = Usuario.objects.get(nombre_usuario="nuevo")
        self.assertEqual(usuario.rol, "CORREDOR")
        self.assertTrue(usuario.check_password("clave123"))
        self.assertTrue(
            Auditoria.objects.filter(
                accion="CREAR",
                entidad="Usuario",
                usuario=usuario,
                exitoso=True,
            ).exists()
        )

        response = self.client.post(
            "/api/login/",
            {"nombre_usuario": "nuevo", "contrasenia": "clave123"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)

    def test_registro_ignora_rol_enviado(self):
        response = self.client.post(
            "/api/registro/",
            {
                "nombre": "Nuevo Corredor",
                "nombre_usuario": "nuevo",
                "contrasenia": "clave123",
                "rol": "ADMIN",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Usuario.objects.get(nombre_usuario="nuevo").rol, "CORREDOR")

    def test_registro_rechaza_usuario_duplicado(self):
        Usuario.objects.create(
            nombre="Existente",
            nombre_usuario="repetido",
            contrasenia="x",
            rol="CORREDOR",
        )

        response = self.client.post(
            "/api/registro/",
            {
                "nombre": "Nuevo Corredor",
                "nombre_usuario": "repetido",
                "contrasenia": "clave123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("nombre_usuario", response.data)

    def test_registro_rechaza_contrasenia_corta(self):
        response = self.client.post(
            "/api/registro/",
            {
                "nombre": "Nuevo Corredor",
                "nombre_usuario": "nuevo",
                "contrasenia": "123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("contrasenia", response.data)
        self.assertFalse(Usuario.objects.filter(nombre_usuario="nuevo").exists())


class UsuarioPermissionTests(BaseApiTest):
    def test_admin_no_puede_cambiar_contrasenia(self):
        self.auth(self.admin)
        response = self.client.put(
            f"/api/usuarios/{self.corredor.id}/",
            {
                "nombre": "Corredor Uno Editado",
                "nombre_usuario": "corredor1",
                "rol": "CORREDOR",
                "contrasenia": "nueva123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.corredor.refresh_from_db()
        self.assertTrue(self.corredor.check_password("corredor123"))

    def test_admin_puede_editar_datos_sin_contrasenia(self):
        self.auth(self.admin)
        response = self.client.put(
            f"/api/usuarios/{self.corredor.id}/",
            {
                "nombre": "Corredor Uno Editado",
                "nombre_usuario": "corredor1",
                "rol": "CORREDOR",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.corredor.refresh_from_db()
        self.assertEqual(self.corredor.nombre, "Corredor Uno Editado")

    def test_corredor_no_puede_listar_usuarios(self):
        self.auth(self.corredor)
        response = self.client.get("/api/usuarios/")

        self.assertEqual(response.status_code, 403)


class CalificacionTests(BaseApiTest):
    def crear_calificacion(self, usuario, codigo="CT-1"):
        return CalificacionTributaria.objects.create(
            usuario=usuario,
            codigo=codigo,
            emisor="Empresa",
            anio=2025,
            criterio="MONTO",
            valor=1000,
        )

    def test_admin_puede_editar_calificacion_de_corredor(self):
        calificacion = self.crear_calificacion(self.corredor)
        self.auth(self.admin)

        response = self.client.put(
            f"/api/calificaciones/{calificacion.id}/",
            {
                "codigo": "CT-1",
                "emisor": "Empresa Editada",
                "anio": 2025,
                "criterio": "MONTO",
                "valor": "2000.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        calificacion.refresh_from_db()
        self.assertEqual(calificacion.emisor, "Empresa Editada")

    def test_admin_puede_asignar_calificacion_a_corredor(self):
        self.auth(self.admin)
        response = self.client.post(
            "/api/calificaciones/",
            {
                "codigo": "CT-9",
                "emisor": "Empresa",
                "anio": 2025,
                "criterio": "MONTO",
                "valor": "500.00",
                "usuario_id": self.corredor.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        calificacion = CalificacionTributaria.objects.get(codigo="CT-9")
        self.assertEqual(calificacion.usuario, self.corredor)

    def test_corredor_no_puede_editar_calificacion_ajena(self):
        calificacion = self.crear_calificacion(self.otro)
        self.auth(self.corredor)

        response = self.client.put(
            f"/api/calificaciones/{calificacion.id}/",
            {
                "codigo": "CT-1",
                "emisor": "Intento",
                "anio": 2025,
                "criterio": "MONTO",
                "valor": "1.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 404)

    def test_corredor_no_puede_asignar_duenio(self):
        self.auth(self.corredor)
        response = self.client.post(
            "/api/calificaciones/",
            {
                "codigo": "CT-10",
                "emisor": "Empresa",
                "anio": 2025,
                "criterio": "MONTO",
                "valor": "500.00",
                "usuario_id": self.otro.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_validaciones_de_calificacion(self):
        self.auth(self.corredor)

        response = self.client.post(
            "/api/calificaciones/",
            {
                "codigo": "CT-11",
                "emisor": "Empresa",
                "anio": 1800,
                "criterio": "MONTO",
                "valor": "-1.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_crear_calificacion_genera_auditoria(self):
        self.auth(self.corredor)
        response = self.client.post(
            "/api/calificaciones/",
            {
                "codigo": "CT-12",
                "emisor": "Empresa",
                "anio": 2025,
                "criterio": "MONTO",
                "valor": "100.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            Auditoria.objects.filter(
                accion="CREAR",
                entidad="CalificacionTributaria",
                usuario=self.corredor,
            ).exists()
        )


class DeclaracionTests(BaseApiTest):
    def test_corredor_crea_y_edita_su_declaracion(self):
        self.auth(self.corredor)
        response = self.client.post(
            "/api/declaraciones/",
            {"emisor": "Empresa", "anio": 2024},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        declaracion = DeclaracionJurada.objects.get(id=response.data["id"])
        self.assertEqual(declaracion.usuario, self.corredor)

        response = self.client.put(
            f"/api/declaraciones/{declaracion.id}/",
            {"emisor": "Empresa Editada", "anio": 2024},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        declaracion.refresh_from_db()
        self.assertEqual(declaracion.emisor, "Empresa Editada")

    def test_admin_puede_editar_y_eliminar_declaracion_ajena(self):
        declaracion = DeclaracionJurada.objects.create(
            usuario=self.corredor,
            emisor="Empresa",
            anio=2024,
        )
        self.auth(self.admin)

        response = self.client.put(
            f"/api/declaraciones/{declaracion.id}/",
            {"emisor": "Empresa Admin", "anio": 2024},
            format="json",
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.delete(f"/api/declaraciones/{declaracion.id}/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(DeclaracionJurada.objects.filter(id=declaracion.id).exists())

    def test_corredor_no_puede_editar_declaracion_ajena(self):
        declaracion = DeclaracionJurada.objects.create(
            usuario=self.otro,
            emisor="Empresa",
            anio=2024,
        )
        self.auth(self.corredor)

        response = self.client.put(
            f"/api/declaraciones/{declaracion.id}/",
            {"emisor": "Intento", "anio": 2024},
            format="json",
        )

        self.assertEqual(response.status_code, 404)


class CargaMasivaTests(BaseApiTest):
    def archivo(self, contenido):
        return SimpleUploadedFile(
            "calificaciones.csv",
            contenido.encode("utf-8"),
            content_type="text/csv",
        )

    def test_importa_csv_con_bom_y_punto_y_coma(self):
        self.auth(self.corredor)
        contenido = (
            "\ufeffID;Emisor;Año;Criterio;Valor\n"
            "CT-100;Empresa A;2025;MONTO;1.500,50\n"
        )

        response = self.client.post(
            "/api/carga/",
            {"archivo": self.archivo(contenido)},
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        calificacion = CalificacionTributaria.objects.get(codigo="CT-100")
        self.assertEqual(calificacion.usuario, self.corredor)
        self.assertEqual(str(calificacion.valor), "1500.50")

    def test_admin_importa_para_corredor(self):
        self.auth(self.admin)
        contenido = (
            "ID,Emisor,Año,Criterio,Valor\n"
            "CT-200,Empresa B,2025,FACTOR,0.25\n"
        )

        response = self.client.post(
            "/api/carga/",
            {
                "archivo": self.archivo(contenido),
                "usuario_id": self.corredor.id,
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        calificacion = CalificacionTributaria.objects.get(codigo="CT-200")
        self.assertEqual(calificacion.usuario, self.corredor)

    def test_csv_invalido_no_importa_y_audita_fallo(self):
        self.auth(self.corredor)
        contenido = (
            "ID,Emisor,Año,Criterio,Valor\n"
            ",Empresa C,2025,MONTO,100\n"
        )

        response = self.client.post(
            "/api/carga/",
            {"archivo": self.archivo(contenido)},
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(CalificacionTributaria.objects.filter(emisor="Empresa C").exists())
        self.assertTrue(
            Auditoria.objects.filter(
                accion="IMPORTAR",
                exitoso=False,
                usuario=self.corredor,
            ).exists()
        )


class AuditoriaTests(BaseApiTest):
    def test_admin_puede_ver_auditoria(self):
        Auditoria.objects.create(
            accion="LOGIN",
            entidad="Usuario",
            usuario=self.admin,
        )
        self.auth(self.admin)

        response = self.client.get("/api/auditoria/")

        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.data), 1)

    def test_corredor_no_puede_ver_auditoria(self):
        self.auth(self.corredor)

        response = self.client.get("/api/auditoria/")

        self.assertEqual(response.status_code, 403)
