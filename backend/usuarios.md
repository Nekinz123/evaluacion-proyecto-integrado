SUPERUSUARIO
USUARIO    = agustin
CONTRASEÑA = agustin123

USUARIO BD
USUARIO    = Agustin123
CONTRASEÑA = 123

PASO A PASO:
1. Definir y migrar modelos: "CalificacionesTributarias" y "Usuario"
2. Crear los serializers y viewsets iniciales para modelos "CalificacionesTributarias" y "Usuario"
3. Configurar panel de admin, añadir modelos correspondientes y crear superusuario
4. AÑADIR URLS - ROUTER : "calificaciones/, usuarios/"; Crea un CRUD sobre ambos modelos bajo su endpoint correspondiente
5. AÑADIR URLS - POST   : "login/, logout/";            Permite iniciar y cerrar sesión
6. Devolver datos solicitados según tipo de rol
7. AÑADIR URLS - GET    : "me/";                        Devuelve información personal
8. 