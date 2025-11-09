# TrailoGo Backend API

Backend REST API para aplicación de traducción y aprendizaje de idiomas construido con Python, FastAPI y Google Cloud Platform.

## Características

- **API REST completa** con FastAPI
- **Autenticación completa** con Firebase Auth
- **Verificación por email** con códigos de 6 dígitos
- **Autenticación de dos factores (2FA)** en todos los logins
- **Recuperación de contraseña** con códigos temporales
- **Rate limiting** para prevenir abuso
- **Base de datos** Firestore (NoSQL)
- **Servicio de email** integrado con SendGrid
- **Almacenamiento** Google Cloud Storage  
- **Gestión de secretos** Secret Manager
- **IA Generativa** Vertex AI / Gemini
- **Documentación automática** Swagger UI
- **Deploy ready** Google Cloud Run

## Requisitos

- Python 3.11+
- Proyecto Google Cloud Platform
- Firestore en modo Native
- Google Cloud CLI configurado
- Cuenta SendGrid para envío de emails
- Firebase Web API Key configurada

## Configuración inicial

### 1. Clonar y instalar dependencias

```bash
git clone <repository-url>
cd TralioGo-Backend
pip install -r requirements.txt
```

### 2. Configurar Google Cloud

```bash
gcloud auth application-default login
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

### 3. Habilitar APIs necesarias

```bash
gcloud services enable firestore.googleapis.com
gcloud services enable storage-api.googleapis.com  
gcloud services enable secretmanager.googleapis.com
gcloud services enable aiplatform.googleapis.com
```

### 4. Configurar variables de entorno

Copia `.env.example` a `.env` y ajusta los valores:

```bash
cp .env.example .env
```

Edita `.env`:
```env
# Autenticación
REQUIRE_AUTH=true

# Google Cloud Platform  
GCLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_PROJECT=your-project-id

# Firebase
GOOGLE_APPLICATION_CREDENTIALS=./firebase-service-account.json
FIREBASE_WEB_API_KEY=your-firebase-web-api-key

# Email service (SendGrid)
SENDGRID_API_KEY=your-sendgrid-api-key
FROM_EMAIL=your-verified-sender@domain.com

# Vertex AI / Gemini
VERTEX_LOCATION=us-central1
VERTEX_MODEL=gemini-2.0-flash-001

# Aplicación
PORT=8080
HOST=0.0.0.0

# Desarrollo
DEBUG=true
```

### 5. Configurar Firebase

1. Descarga el archivo de credenciales de Firebase Admin SDK
2. Renómbralo a `firebase-service-account.json` y colócalo en la raíz del proyecto
3. Obtén tu Firebase Web API Key desde Firebase Console > Project Settings > General

### 6. Configurar SendGrid

1. Crea una cuenta en SendGrid
2. Genera un API Key en SendGrid Dashboard
3. Verifica tu dominio de envío de emails en SendGrid

## Ejecución local

```bash
uvicorn app.main:app --reload --port 8080
```

La aplicación estará disponible en:
- **API**: http://localhost:8080
- **Health check**: http://localhost:8080/healthz  
- **Documentación**: http://localhost:8080/docs

## Endpoints principales

### Autenticación y usuarios
- `POST /api/v1/users/` - Crear usuario (con verificación automática)
- `POST /api/v1/auth/verify-email` - Verificar email con código de 6 dígitos
- `POST /api/v1/auth/login` - Login que siempre envía código 2FA
- `POST /api/v1/auth/login-with-password` - Login con validación de contraseña + 2FA
- `POST /api/v1/auth/complete-login` - Completar login con código 2FA
- `POST /api/v1/auth/forgot-password` - Solicitar código de recuperación
- `POST /api/v1/auth/verify-reset-code` - Verificar código y obtener token de reset
- `POST /api/v1/auth/reset-password` - Cambiar contraseña con token
- `POST /api/v1/auth/resend-verification` - Reenviar código de verificación

### Gestión de usuarios
- `GET /api/v1/users/` - Listar usuarios
- `GET /api/v1/users/{id}` - Obtener usuario
- `PUT /api/v1/users/{id}` - Actualizar usuario
- `DELETE /api/v1/users/{id}` - Eliminar usuario

### Historial de traducciones
- `GET /api/v1/history/` - Listar historial (filtrable por userId)
- `POST /api/v1/history/` - Crear registro
- `GET /api/v1/history/{id}` - Obtener registro
- `PUT /api/v1/history/{id}` - Actualizar registro
- `DELETE /api/v1/history/{id}` - Eliminar registro

### Objetos detectados
- `GET /api/v1/objects/` - Listar objetos (filtrable por createdBy)
- `POST /api/v1/objects/` - Crear objeto
- `GET /api/v1/objects/{id}` - Obtener objeto
- `PUT /api/v1/objects/{id}` - Actualizar objeto
- `DELETE /api/v1/objects/{id}` - Eliminar objeto

### Feature flags  
- `GET /api/v1/flags/` - Listar flags (filtrable por scope/key)
- `POST /api/v1/flags/` - Crear flag
- `GET /api/v1/flags/{id}` - Obtener flag
- `PUT /api/v1/flags/{id}` - Actualizar flag
- `DELETE /api/v1/flags/{id}` - Eliminar flag

### Gestión de secretos
- `GET /api/v1/secrets/` - Listar secretos
- `POST /api/v1/secrets/` - Crear secreto
- `GET /api/v1/secrets/{key}` - Obtener valor
- `PUT /api/v1/secrets/{key}` - Actualizar valor
- `DELETE /api/v1/secrets/{key}` - Eliminar secreto

### IA y prompts
- `GET /api/v1/prompts/` - Listar prompts ejecutados
- `POST /api/v1/prompts/` - Ejecutar prompt con Vertex AI
- `GET /api/v1/prompts/{id}` - Obtener prompt
- `PUT /api/v1/prompts/{id}` - Actualizar metadatos
- `DELETE /api/v1/prompts/{id}` - Eliminar prompt

## Flujos de autenticación

### Registro de usuario
1. `POST /api/v1/users/` - Crear cuenta con email y contraseña
2. Se envía automáticamente código de verificación de 6 dígitos
3. `POST /api/v1/auth/verify-email` - Verificar email con código

### Login con validación de contraseña (recomendado)
1. `POST /api/v1/auth/login-with-password` - Enviar email y contraseña
2. Si la contraseña es correcta, se envía código 2FA por email
3. `POST /api/v1/auth/complete-login` - Completar login con código 2FA

### Login tradicional (solo email)
1. `POST /api/v1/auth/login` - Enviar solo email
2. Se envía código 2FA automáticamente
3. `POST /api/v1/auth/complete-login` - Completar login con código 2FA

### Recuperación de contraseña
1. `POST /api/v1/auth/forgot-password` - Solicitar recuperación
2. `POST /api/v1/auth/verify-reset-code` - Verificar código y obtener token
3. `POST /api/v1/auth/reset-password` - Cambiar contraseña con token

### Rate limiting
- Máximo 3 intentos de verificación por minuto
- Bloqueo de 10 minutos después de exceder el límite
- Los códigos expiran en 15 minutos

### Headers requeridos
Para endpoints protegidos:
```
Authorization: Bearer <Firebase_ID_Token>
Content-Type: application/json
```

## Ingesta de datos

### Desde archivos JSON

```bash
cd ingesta
python ingestar_firestore.py --collection users --file users.json
python ingestar_firestore.py --collection history --file history.json  
python ingestar_firestore.py --collection objects --file objects.json
python ingestar_firestore.py --collection flags --file flags.json
```

### Generar datos sintéticos

```bash
python ingestar_firestore.py --collection users --generate 50
python ingestar_firestore.py --collection history --generate 100
```

### Modo dry-run

```bash
python ingestar_firestore.py --collection users --file users.json --dry-run
```

## Testing

### Scripts de prueba de autenticación

```bash
python test_2fa_login.py         # Prueba login con 2FA
python test_login_flow.py        # Prueba flujo de login completo
python test_password_reset.py    # Prueba recuperación de contraseña
python test_login_with_password.py  # Prueba login con validación de contraseña
```

### Scripts de prueba de servicios

```bash
python test_firestore.py    # Conectividad Firestore
python test_storage.py      # Google Cloud Storage  
python test_secrets.py      # Secret Manager
python test_vertex.py       # Vertex AI / Gemini
```

## Colección de Postman

### Uso con autenticación automática

La colección `TrailoGo_Postman_Collection.json` incluye autenticación automática con Firebase ID Tokens:

#### Características

- **Token automático**: Genera tokens Firebase automáticamente
- **Auto-renovación**: Los tokens se renuevan antes de expirar
- **CRUD completo**: Endpoints para Users, History, Objects, Flags
- **Tests incluidos**: Validación automática de respuestas

#### Variables configuradas

- `baseUrl`: Endpoint de la API (por defecto: `http://localhost:8080/api/v1`)
- `idToken`: Token Firebase (se maneja automáticamente)
- `lastId`: ID del último documento creado
- `tokenExpiry`: Timestamp de expiración del token

#### Cómo usar

1. **Importar colección** en Postman
2. **Configurar environment** (opcional):
   ```
   baseUrl: http://localhost:8080/api/v1
   ```
3. **Ejecutar autenticación**:
   - Ejecuta `AUTH > GET TOKEN (Auto)` una vez
4. **Usar endpoints**:
   - Todos los demás requests funcionarán automáticamente
   - El token se renueva automáticamente cuando sea necesario

#### Flujo recomendado

Para cada recurso (Users, History, Objects, Flags):
```
LIST → CREATE → GET → UPDATE → DELETE
```

#### Requisitos

- API ejecutándose en `http://localhost:8080`
- Autenticación habilitada (`REQUIRE_AUTH=true`)
- Firebase Admin configurado
- Dependencia: `pip install firebase-admin`

### Testing sin Postman

Si prefieres usar scripts Python directamente:

```bash
cd clientes
python cliente_users.py     # Prueba CRUD usuarios
python cliente_history.py   # Prueba CRUD historial
python cliente_objects.py   # Prueba CRUD objetos
python cliente_flags.py     # Prueba CRUD flags
python cliente_secrets.py   # Prueba gestión secretos
python cliente_prompts.py   # Prueba IA/prompts
```

## Deploy a Google Cloud Run (Esto no aplica de momento, no para este entregable)

### 1. Build y push imagen

```bash
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/traliogo-api

# O con Docker
docker build -t gcr.io/YOUR_PROJECT_ID/traliogo-api .
docker push gcr.io/YOUR_PROJECT_ID/traliogo-api
```

### 2. Deploy servicio

```bash
gcloud run deploy traliogo-api \
  --image gcr.io/YOUR_PROJECT_ID/traliogo-api \
  --platform managed \
  --region us-central1 \
  --set-env-vars REQUIRE_AUTH=true,GCLOUD_PROJECT=YOUR_PROJECT_ID \
  --allow-unauthenticated
```

## Estructura del proyecto

```
.
├── app/
│   ├── main.py              # Aplicación FastAPI principal
│   ├── deps.py              # Dependencias (DB, auth)
│   ├── models.py            # Modelos Pydantic
│   ├── email_service.py     # Servicio de envío de emails (SendGrid)
│   ├── verification_service.py  # Gestión de códigos de verificación
│   ├── rate_limiter.py      # Rate limiting para verificaciones
│   └── routers/             # Endpoints organizados
│       ├── auth.py          # Autenticación y verificación
│       ├── users.py         # Gestión de usuarios
│       ├── history.py       # Historial de traducciones
│       ├── objects.py       # Objetos detectados
│       ├── flags.py         # Feature flags
│       ├── secrets.py       # Gestión de secretos
│       └── ai.py            # IA y prompts
├── ingesta/                 # Scripts de ingesta de datos
│   ├── ingestar_firestore.py
│   ├── users.json
│   ├── history.json
│   ├── objects.json
│   └── flags.json
├── clientes/                # Scripts de prueba de endpoints
├── test_*.py                # Tests de conectividad y autenticación
├── firebase-service-account.json  # Credenciales Firebase (no incluir en git)
├── .env                     # Variables de entorno (no incluir en git)
├── .env.example             # Template variables de entorno
├── requirements.txt         # Dependencias Python
├── Dockerfile              # Imagen Docker
└── firestore.indexes.json  # Configuración índices Firestore
```

## Desarrollo

### Agregar nuevos endpoints

1. Crear router en `app/routers/`
2. Definir modelos en `app/models.py`  
3. Registrar router en `app/main.py`
4. Crear tests en `clientes/`

### Variables de entorno disponibles

Ver `.env.example` para lista completa de variables configurables.

### Logs y debugging

- Logs de aplicación en stdout
- FastAPI debug mode con `DEBUG=true`
- Swagger UI disponible en `/docs`

## Troubleshooting

### Error "API has not been used"
```bash
gcloud services enable <api-name>.googleapis.com
```

### Error "The query requires an index"
Usar las URLs proporcionadas en logs de error o configurar `firestore.indexes.json`

### Error de autenticación
```bash
gcloud auth application-default login
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

## Licencia

Este proyecto está bajo una licencia privada. Todos los derechos reservados.