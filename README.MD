# NUAM - Gestión de calificaciones tributarias y declaraciones juradas

Aplicación local con backend Django + DRF, base de datos MySQL y frontend React + Vite.

## Funcionalidades

- Login por token para dos roles: `ADMIN` y `CORREDOR`.
- Registro público de cuentas desde el login; las cuentas nuevas se crean como `CORREDOR`.
- Calificaciones tributarias: listar, filtrar, crear, editar y eliminar.
- Declaraciones juradas: listar, filtrar, crear, editar y eliminar.
- Carga masiva de calificaciones por CSV.
- Administración de usuarios.
- Auditoría de operaciones en base de datos.
- El administrador puede gestionar todos los registros y asignarlos a un corredor.
- El administrador no puede cambiar contraseñas de usuarios; solo se define al crear la cuenta.
- El corredor solo puede ver y modificar sus propios registros.

## Requisitos

- Python 3.12 o superior.
- MySQL 8 o superior.
- Node.js 20 o superior.
- npm.

## Backend

```powershell
cd backend
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Variables en `backend/.env` (usar `backend/.env.example` como plantilla para local y `backend/.env.production.example` para producción):

```env
DB_NAME=BD_NUAM
DB_USER=root
DB_PASSWORD=root
DB_HOST=127.0.0.1
DB_PORT=3306
DJANGO_SECRET_KEY=cambia_esta_clave
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
CORS_ALLOWED_ORIGINS=http://127.0.0.1:5173,http://localhost:5173
CSRF_TRUSTED_ORIGINS=http://127.0.0.1:5173,http://localhost:5173
```

El archivo `.env` no debe subirse al repositorio.

### Migraciones y superusuario

```powershell
python manage.py migrate
python manage.py createsuperuser
```

El panel `/admin` usa el usuario de Django. Los usuarios de la aplicación (`ADMIN` y `CORREDOR`) se crean desde el panel de administración de la app o desde `/admin`; además, cualquier persona puede registrarse desde el login y se crea con rol `CORREDOR`.

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

Variables en `frontend/.env`:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Si el frontend se sirve desde el mismo dominio que el backend, dejar `VITE_API_URL` vacío o sin definir para usar `/api`.

Compilar para producción:

```powershell
npm run build
```

El resultado queda en `frontend/dist`.

## Formato CSV

Columnas obligatorias: `ID`, `Emisor`, `Año`, `Criterio`, `Valor`.

```csv
ID,Emisor,Año,Criterio,Valor
CT-001,Empresa A,2025,MONTO,500000
CT-002,Empresa B,2025,FACTOR,0.25
```

Se aceptan archivos UTF-8 con BOM (Excel), delimitador `,` o `;` y valores con separadores de miles/decimales.

## Endpoints principales

- `POST /api/login/`
- `POST /api/registro/` (público, crea usuario `CORREDOR`)
- `POST /api/logout/`
- `GET /api/me/`
- `GET /api/health/`
- `GET|POST /api/usuarios/`
- `GET|PUT|PATCH|DELETE /api/usuarios/{id}/`
- `GET|POST /api/calificaciones/`
- `GET|PUT|PATCH|DELETE /api/calificaciones/{id}/`
- `GET|POST /api/declaraciones/`
- `GET|PUT|PATCH|DELETE /api/declaraciones/{id}/`
- `POST /api/carga/`
- `GET /api/auditoria/` (solo administrador)

La autenticación se envía en el header `Authorization` con el token entregado por el login.

## Auditoría

La tabla `Auditoria` registra:

- Inicios de sesión exitosos y fallidos.
- Cierres de sesión.
- Creación, actualización y eliminación de usuarios, calificaciones y declaraciones.
- Importaciones CSV exitosas y fallidas.
- Intentos de asignación de dueño no permitidos.

Cada registro incluye usuario, acción, entidad, identificador, detalle, IP, user agent, fecha y resultado.

## Tests

```powershell
cd backend
python manage.py test nuamApp
```

Los tests cubren login, registro público, permisos por rol, restricción de cambio de contraseña, validaciones, CRUD de declaraciones, carga CSV y auditoría.

## Estructura

```text
backend/
  core/          configuración Django
  nuamApp/       modelos, serializers, views, viewsets, permisos, auditoría y tests
frontend/
  src/           aplicación React
```

## Despliegue

Para producción:

1. Configurar `DEBUG=False`.
2. Definir `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS` y `DJANGO_SECRET_KEY`.
3. Ejecutar `python manage.py migrate` y `python manage.py collectstatic`.
4. Servir el backend con Gunicorn detrás de Nginx.
5. Servir `frontend/dist` con Nginx.
6. Configurar HTTPS.
7. Mantener respaldos periódicos de MySQL.

No incluir `.env`, `staticfiles`, `node_modules` ni `dist` en el repositorio.
