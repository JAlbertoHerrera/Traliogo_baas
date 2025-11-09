from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
import firebase_admin
from firebase_admin import auth, credentials
import os
import logging
from typing import Optional
from dotenv import load_dotenv
from datetime import datetime, timezone, timedelta
from ..deps import auth_dependency, get_db
from ..rate_limiter import EmailVerificationRateLimiter
from ..email_service import EmailService
from ..verification_service import VerificationCodeService

load_dotenv()

router = APIRouter()
logger = logging.getLogger(__name__)

class LoginRequest(BaseModel):
    user_id: str = "test-user-123"
    email: Optional[str] = "test@trailogo.com"

class TokenResponse(BaseModel):
    token: str
    expires_in: int
    user_id: str

class VerifyTokenResponse(BaseModel):
    valid: bool
    user_id: str
    email: Optional[str] = None
    expired: bool = False

class EmailVerificationRequest(BaseModel):
    email: str

class LoginWithPasswordRequest(BaseModel):
    email: str
    password: str

class EmailVerificationResponse(BaseModel):
    message: str
    sent: bool
    attempts_remaining: Optional[int] = None
    blocked_until: Optional[str] = None

class LoginResponse(BaseModel):
    success: bool
    user_id: str
    email: str
    email_verified: bool
    message: str
    token: Optional[str] = None

class VerificationCodeRequest(BaseModel):
    email: str
    code: Optional[str] = None

class VerificationCodeResponse(BaseModel):
    success: bool
    message: str
    expires_in_minutes: Optional[int] = None

class PasswordResetRequest(BaseModel):
    email: str
    code: Optional[str] = None
    new_password: Optional[str] = None
    reset_token: Optional[str] = None  # Token temporal en lugar de código

class PasswordResetResponse(BaseModel):
    success: bool
    message: str
    expires_in_minutes: Optional[int] = None
    reset_token: Optional[str] = None  # Token temporal para cambiar contraseña

@router.post("/auth/token", response_model=TokenResponse, tags=["auth"])
async def generate_test_token(request: LoginRequest):
    """
    Genera un token de Firebase para testing automático.
    Este endpoint está diseñado para facilitar las pruebas con Postman.
    """
    try:
        # Inicializar Firebase Admin si no está inicializado
        if not firebase_admin._apps:
            project_id = os.getenv('GCLOUD_PROJECT', 'trailogo-dev')
            credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
            
            if credentials_path:
                # Normalizar ruta para Windows
                credentials_path = os.path.normpath(credentials_path)
                
                if os.path.exists(credentials_path):
                    cred = credentials.Certificate(credentials_path)
                    firebase_admin.initialize_app(cred, options={'projectId': project_id})
                else:
                    raise Exception(f"Archivo de credenciales no encontrado: {credentials_path}")
            else:
                raise Exception("GOOGLE_APPLICATION_CREDENTIALS no está configurado")
        
        # Crear custom token (sin claims por simplicidad)
        custom_token = auth.create_custom_token(request.user_id)
        
        return TokenResponse(
            token=custom_token.decode('utf-8'),
            expires_in=3600,  # 1 hora
            user_id=request.user_id
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generando token: {str(e)}"
        )

@router.get("/auth/health", tags=["auth"])
async def auth_health():
    """
    Verifica que Firebase Admin esté configurado correctamente
    """
    try:
        if not firebase_admin._apps:
            project_id = os.getenv('GCLOUD_PROJECT', 'trailogo-dev')
            credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
            
            if credentials_path:
                # Normalizar ruta para Windows
                credentials_path = os.path.normpath(credentials_path)
                
                if os.path.exists(credentials_path):
                    cred = credentials.Certificate(credentials_path)
                    firebase_admin.initialize_app(cred, options={'projectId': project_id})
                else:
                    raise Exception(f"Archivo de credenciales no encontrado: {credentials_path}")
            else:
                raise Exception("GOOGLE_APPLICATION_CREDENTIALS no está configurado")
        
        # Intentar crear un token de prueba
        test_token = auth.create_custom_token("health-check")
        
        return {
            "status": "ok",
            "firebase_admin": "initialized",
            "can_generate_tokens": True
        }
        
    except Exception as e:
        return {
            "status": "error",
            "firebase_admin": "error",
            "can_generate_tokens": False,
            "error": str(e)
        }

@router.get("/auth/verify-token", response_model=VerifyTokenResponse, tags=["auth"])
async def verify_token(user_info = Depends(auth_dependency)):
    """
    Verifica si el token enviado en el header Authorization es válido
    """
    try:
        if user_info:
            return VerifyTokenResponse(
                valid=True,
                user_id=user_info.get("uid", "unknown"),
                email=user_info.get("email"),
                expired=False
            )
        else:
            return VerifyTokenResponse(
                valid=True,
                user_id="anonymous",
                expired=False
            )
    except HTTPException as e:
        if e.status_code == 401:
            return VerifyTokenResponse(
                valid=False,
                user_id="",
                expired=True
            )
        raise e

@router.post("/auth/send-verification-email", response_model=EmailVerificationResponse, tags=["auth"])
async def send_verification_email(request: EmailVerificationRequest, db = Depends(get_db)):
    """
    Envía un email de verificación al usuario con rate limiting
    """
    try:
        # Verificar rate limiting
        rate_limiter = EmailVerificationRateLimiter(db)
        rate_check = rate_limiter.check_rate_limit(request.email)
        
        if not rate_check["allowed"]:
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "rate_limit_exceeded",
                    "message": rate_check["message"],
                    "blocked_until": rate_check["blocked_until"]
                }
            )
        
        # Inicializar Firebase Admin si no está inicializado
        if not firebase_admin._apps:
            project_id = os.getenv('GCLOUD_PROJECT', 'traliogo-55b54')
            credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
            
            if credentials_path:
                credentials_path = os.path.normpath(credentials_path)
                if os.path.exists(credentials_path):
                    cred = credentials.Certificate(credentials_path)
                    firebase_admin.initialize_app(cred, options={'projectId': project_id})
                else:
                    raise Exception(f"Archivo de credenciales no encontrado: {credentials_path}")
            else:
                raise Exception("GOOGLE_APPLICATION_CREDENTIALS no está configurado")
        
        # Generar link de verificación de email
        verification_link = auth.generate_email_verification_link(request.email)
        
        # Enviar email usando SendGrid
        email_service = EmailService()
        email_sent = email_service.send_verification_email(request.email, verification_link)
        
        if email_sent:
            return EmailVerificationResponse(
                message=f"Email de verificación enviado a {request.email}",
                sent=True,
                attempts_remaining=rate_check["attempts_remaining"],
                blocked_until=rate_check["blocked_until"]
            )
        else:
            # Si SendGrid falla, al menos mostrar el link para desarrollo
            print(f"Email verification link for {request.email}: {verification_link}")
            return EmailVerificationResponse(
                message=f"Email no pudo ser enviado, pero el link fue generado: {verification_link}",
                sent=False,
                attempts_remaining=rate_check["attempts_remaining"],
                blocked_until=rate_check["blocked_until"]
            )
        
    except HTTPException:
        raise
    except auth.UserNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado. Debe crear una cuenta primero."
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error enviando email de verificación: {str(e)}"
        )

@router.post("/auth/verify-email", tags=["auth"])
async def verify_email_status(request: EmailVerificationRequest, db = Depends(get_db)):
    """
    Verifica el estado de verificación del email y actualiza el usuario en Firestore
    """
    try:
        # Inicializar Firebase Admin si no está inicializado
        if not firebase_admin._apps:
            project_id = os.getenv('GCLOUD_PROJECT', 'traliogo-55b54')
            credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
            
            if credentials_path:
                credentials_path = os.path.normpath(credentials_path)
                if os.path.exists(credentials_path):
                    cred = credentials.Certificate(credentials_path)
                    firebase_admin.initialize_app(cred, options={'projectId': project_id})
                else:
                    raise Exception(f"Archivo de credenciales no encontrado: {credentials_path}")
            else:
                raise Exception("GOOGLE_APPLICATION_CREDENTIALS no está configurado")
        
        # Obtener usuario de Firebase Auth
        user = auth.get_user_by_email(request.email)
        
        # Actualizar estado en Firestore
        users_query = db.collection("users").where("email", "==", request.email).limit(1)
        users = list(users_query.stream())
        
        if users:
            user_doc = users[0]
            user_doc.reference.update({"emailVerified": user.email_verified})
            
            return {
                "email": request.email,
                "verified": user.email_verified,
                "updated": True
            }
        else:
            return {
                "email": request.email,
                "verified": user.email_verified,
                "updated": False,
                "message": "Usuario no encontrado en Firestore"
            }
        
    except auth.UserNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado en Firebase Auth"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error verificando email: {str(e)}"
        )

@router.post("/auth/login", response_model=LoginResponse, tags=["auth"])
async def login_with_verification_check(request: EmailVerificationRequest, db = Depends(get_db)):
    """
    Verifica el login y el estado de verificación del email
    """
    try:
        # Inicializar Firebase Admin si no está inicializado
        if not firebase_admin._apps:
            project_id = os.getenv('GCLOUD_PROJECT', 'traliogo-55b54')
            credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
            
            if credentials_path:
                credentials_path = os.path.normpath(credentials_path)
                if os.path.exists(credentials_path):
                    cred = credentials.Certificate(credentials_path)
                    firebase_admin.initialize_app(cred, options={'projectId': project_id})
                else:
                    raise Exception(f"Archivo de credenciales no encontrado: {credentials_path}")
            else:
                raise Exception("GOOGLE_APPLICATION_CREDENTIALS no está configurado")
        
        # Verificar si el usuario existe en Firebase Auth
        try:
            firebase_user = auth.get_user_by_email(request.email)
        except auth.UserNotFoundError:
            raise HTTPException(
                status_code=404,
                detail="Usuario no encontrado. Debe crear una cuenta primero."
            )
        
        # Buscar usuario en Firestore
        users_query = db.collection("users").where("email", "==", request.email).limit(1)
        users = list(users_query.stream())
        
        if not users:
            raise HTTPException(
                status_code=404,
                detail="Usuario no encontrado en la base de datos"
            )
        
        user_doc = users[0]
        user_data = user_doc.to_dict()
        
        # Actualizar estado de verificación desde Firebase Auth
        user_doc.reference.update({"emailVerified": firebase_user.email_verified})
        
        # SIEMPRE enviar código de verificación en cada login (2FA)
        rate_limiter = EmailVerificationRateLimiter(db)
        rate_check = rate_limiter.check_rate_limit(request.email)
        
        if rate_check["allowed"]:
            # Enviar código automáticamente
            verification_service = VerificationCodeService(db)
            code_result = verification_service.send_verification_code(request.email)
            
            if code_result["success"]:
                message = "Código de verificación enviado a tu email para completar el login."
            else:
                message = "Error enviando código. Intenta nuevamente."
        else:
            # Rate limited
            message = f"Demasiados intentos. {rate_check['message']}"
        
        return LoginResponse(
            success=False,  # Login no completado hasta verificar código
            user_id=firebase_user.uid,
            email=request.email,
            email_verified=firebase_user.email_verified,
            message=message,
            token=None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error en login: {str(e)}"
        )

@router.post("/auth/login-with-password", response_model=LoginResponse, tags=["auth"])
async def login_with_password_validation(request: LoginWithPasswordRequest, db = Depends(get_db)):
    """
    Login que primero valida la contraseña y luego envía código 2FA
    """
    try:
        # Inicializar Firebase Admin si no está inicializado
        if not firebase_admin._apps:
            project_id = os.getenv('GCLOUD_PROJECT', 'traliogo-55b54')
            credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
            
            if credentials_path:
                credentials_path = os.path.normpath(credentials_path)
                if os.path.exists(credentials_path):
                    cred = credentials.Certificate(credentials_path)
                    firebase_admin.initialize_app(cred, options={'projectId': project_id})
                else:
                    raise Exception(f"Archivo de credenciales no encontrado: {credentials_path}")
            else:
                raise Exception("GOOGLE_APPLICATION_CREDENTIALS no está configurado")
        
        # Paso 1: Verificar credenciales con Firebase Auth
        try:
            # Intentar autenticar con Firebase usando email y contraseña
            from firebase_admin import auth as firebase_auth
            
            # Verificar que el usuario existe
            firebase_user = firebase_auth.get_user_by_email(request.email)
            
            # Firebase Admin SDK no tiene método directo para verificar contraseña
            # Necesitamos usar Firebase Auth REST API
            import requests
            import json
            
            # Firebase Web API key (necesaria para autenticación)
            # Recargar variables de entorno
            from dotenv import load_dotenv
            load_dotenv()
            
            api_key = os.getenv('FIREBASE_WEB_API_KEY')
            logger.info(f"Firebase Web API Key loaded: {api_key[:10]}..." if api_key else "No API key found")
            
            if not api_key:
                # Buscar en Firebase config
                try:
                    with open('firebase-config.json', 'r') as f:
                        config = json.load(f)
                        api_key = config.get('apiKey')
                except:
                    pass
            
            if not api_key:
                raise Exception("FIREBASE_WEB_API_KEY no está configurado")
            
            # Verificar contraseña usando Firebase Auth REST API
            auth_url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={api_key}"
            auth_payload = {
                "email": request.email,
                "password": request.password,
                "returnSecureToken": True
            }
            
            auth_response = requests.post(auth_url, json=auth_payload)
            
            if auth_response.status_code != 200:
                auth_error = auth_response.json()
                error_message = auth_error.get('error', {}).get('message', 'Credenciales inválidas')
                logger.warning(f"Firebase auth failed for {request.email}: {error_message}")
                
                if any(term in error_message for term in ['INVALID_PASSWORD', 'EMAIL_NOT_FOUND', 'INVALID_LOGIN_CREDENTIALS']):
                    raise HTTPException(
                        status_code=401,
                        detail="Email o contraseña incorrectos"
                    )
                else:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Error de autenticación: {error_message}"
                    )
            
            # Paso 2: Contraseña válida, buscar usuario en Firestore
            users_query = db.collection("users").where("email", "==", request.email).limit(1)
            users = list(users_query.stream())
            
            if not users:
                raise HTTPException(
                    status_code=404,
                    detail="Usuario no encontrado en la base de datos"
                )
            
            user_doc = users[0]
            user_data = user_doc.to_dict()
            
            # Actualizar estado de verificación desde Firebase Auth
            user_doc.reference.update({"emailVerified": firebase_user.email_verified})
            
            # Paso 3: Enviar código de verificación 2FA
            rate_limiter = EmailVerificationRateLimiter(db)
            rate_check = rate_limiter.check_rate_limit(request.email)
            
            if rate_check["allowed"]:
                verification_service = VerificationCodeService(db)
                code_result = verification_service.send_verification_code(request.email)
                
                if code_result["success"]:
                    message = "Contraseña válida. Código de verificación enviado a tu email para completar el login."
                    logger.info(f"Password validated and 2FA code sent for {request.email}")
                else:
                    message = "Contraseña válida pero error enviando código 2FA. Intenta nuevamente."
                    logger.error(f"Password valid but failed to send 2FA code for {request.email}")
            else:
                message = f"Contraseña válida pero demasiados intentos de verificación. {rate_check['message']}"
                logger.warning(f"Password valid but rate limited for {request.email}")
            
            return LoginResponse(
                success=False,  # Login no completado hasta verificar código 2FA
                user_id=firebase_user.uid,
                email=request.email,
                email_verified=firebase_user.email_verified,
                message=message,
                token=None
            )
            
        except auth.UserNotFoundError:
            raise HTTPException(
                status_code=404,
                detail="Usuario no encontrado. Debe crear una cuenta primero."
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in password validation login for {request.email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error en login: {str(e)}"
        )

@router.post("/auth/resend-verification", response_model=EmailVerificationResponse, tags=["auth"])
async def resend_verification_email(request: EmailVerificationRequest, db = Depends(get_db)):
    """
    Reenvía el email de verificación con rate limiting
    """
    try:
        # Verificar rate limiting
        rate_limiter = EmailVerificationRateLimiter(db)
        rate_check = rate_limiter.check_rate_limit(request.email)
        
        if not rate_check["allowed"]:
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "rate_limit_exceeded", 
                    "message": rate_check["message"],
                    "blocked_until": rate_check["blocked_until"]
                }
            )
        
        # Inicializar Firebase Admin si no está inicializado
        if not firebase_admin._apps:
            project_id = os.getenv('GCLOUD_PROJECT', 'traliogo-55b54')
            credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
            
            if credentials_path:
                credentials_path = os.path.normpath(credentials_path)
                if os.path.exists(credentials_path):
                    cred = credentials.Certificate(credentials_path)
                    firebase_admin.initialize_app(cred, options={'projectId': project_id})
                else:
                    raise Exception(f"Archivo de credenciales no encontrado: {credentials_path}")
            else:
                raise Exception("GOOGLE_APPLICATION_CREDENTIALS no está configurado")
        
        # Verificar que el usuario existe
        try:
            firebase_user = auth.get_user_by_email(request.email)
        except auth.UserNotFoundError:
            raise HTTPException(
                status_code=404,
                detail="Usuario no encontrado"
            )
        
        # Verificar si ya está verificado
        if firebase_user.email_verified:
            return EmailVerificationResponse(
                message="El email ya está verificado",
                sent=False,
                attempts_remaining=rate_check["attempts_remaining"],
                blocked_until=None
            )
        
        # Generar nuevo link de verificación
        verification_link = auth.generate_email_verification_link(request.email)
        
        # Enviar email usando SendGrid
        email_service = EmailService()
        email_sent = email_service.send_verification_email(request.email, verification_link)
        
        if email_sent:
            return EmailVerificationResponse(
                message=f"Email de verificación reenviado a {request.email}",
                sent=True,
                attempts_remaining=rate_check["attempts_remaining"],
                blocked_until=rate_check["blocked_until"]
            )
        else:
            # Si SendGrid falla, al menos mostrar el link para desarrollo
            print(f"Resend verification link for {request.email}: {verification_link}")
            return EmailVerificationResponse(
                message=f"Email no pudo ser reenviado, pero el link fue generado: {verification_link}",
                sent=False,
                attempts_remaining=rate_check["attempts_remaining"],
                blocked_until=rate_check["blocked_until"]
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error reenviando email de verificación: {str(e)}"
        )

@router.post("/auth/cleanup-verification-attempts", tags=["auth"])
async def cleanup_verification_attempts(db = Depends(get_db)):
    """
    Limpia registros de intentos de verificación expirados (admin endpoint)
    """
    try:
        rate_limiter = EmailVerificationRateLimiter(db)
        deleted_count = rate_limiter.cleanup_expired_records()
        
        return {
            "message": f"Limpieza completada. {deleted_count} registros eliminados",
            "deleted_count": deleted_count
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error en limpieza: {str(e)}"
        )

# NUEVOS ENDPOINTS PARA CÓDIGOS NUMÉRICOS

@router.post("/auth/send-code", response_model=VerificationCodeResponse, tags=["auth"])
async def send_verification_code(request: VerificationCodeRequest, db = Depends(get_db)):
    """
    Envía un código de verificación de 6 dígitos por email
    """
    try:
        # Verificar rate limiting
        rate_limiter = EmailVerificationRateLimiter(db)
        rate_check = rate_limiter.check_rate_limit(request.email)
        
        if not rate_check["allowed"]:
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "rate_limit_exceeded",
                    "message": rate_check["message"],
                    "blocked_until": rate_check["blocked_until"]
                }
            )
        
        # Enviar código
        verification_service = VerificationCodeService(db)
        result = verification_service.send_verification_code(request.email)
        
        if result["success"]:
            return VerificationCodeResponse(
                success=True,
                message=result["message"],
                expires_in_minutes=result["expires_in_minutes"]
            )
        else:
            raise HTTPException(
                status_code=500,
                detail=result["message"]
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error enviando código: {str(e)}"
        )

@router.post("/auth/verify-code", response_model=VerificationCodeResponse, tags=["auth"])
async def verify_code(request: VerificationCodeRequest, db = Depends(get_db)):
    """
    Verifica un código de 6 dígitos
    """
    try:
        if not request.code:
            raise HTTPException(
                status_code=400,
                detail="Código requerido"
            )
        
        verification_service = VerificationCodeService(db)
        result = verification_service.verify_code(request.email, request.code)
        
        if result["valid"]:
            # Actualizar estado en Firestore
            users_query = db.collection("users").where("email", "==", request.email).limit(1)
            users = list(users_query.stream())
            
            if users:
                user_doc = users[0]
                user_doc.reference.update({"emailVerified": True})
            
            # También marcar como verificado en Firebase Auth
            try:
                firebase_user = auth.get_user_by_email(request.email)
                auth.update_user(firebase_user.uid, email_verified=True)
                print(f"Email verified in Firebase Auth for {request.email}")
            except Exception as e:
                print(f"Error updating Firebase Auth verification: {str(e)}")
            
            return VerificationCodeResponse(
                success=True,
                message=result["message"]
            )
        else:
            raise HTTPException(
                status_code=400,
                detail=result["message"]
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error verificando código: {str(e)}"
        )

@router.post("/auth/complete-login", response_model=LoginResponse, tags=["auth"])
async def complete_login(request: VerificationCodeRequest, db = Depends(get_db)):
    """
    Completa el login después de verificar el código
    """
    try:
        if not request.code:
            raise HTTPException(
                status_code=400,
                detail="Código requerido"
            )
        
        # Verificar código
        verification_service = VerificationCodeService(db)
        result = verification_service.verify_code(request.email, request.code)
        
        if not result["valid"]:
            raise HTTPException(
                status_code=400,
                detail=result["message"]
            )
        
        # Código válido - generar token de login
        try:
            firebase_user = auth.get_user_by_email(request.email)
            custom_token = auth.create_custom_token(firebase_user.uid)
            
            return LoginResponse(
                success=True,
                user_id=firebase_user.uid,
                email=request.email,
                email_verified=firebase_user.email_verified,
                message="Login completado exitosamente",
                token=custom_token.decode('utf-8')
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error generando token: {str(e)}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error completando login: {str(e)}"
        )

# ENDPOINTS PARA RECUPERACIÓN DE CONTRASEÑA

@router.post("/auth/forgot-password", response_model=PasswordResetResponse, tags=["auth"])
async def forgot_password(request: PasswordResetRequest, db = Depends(get_db)):
    """
    Envía código de verificación para recuperar contraseña
    """
    try:
        # Verificar que el usuario exista en Firebase Auth
        try:
            firebase_user = auth.get_user_by_email(request.email)
        except auth.UserNotFoundError:
            # Por seguridad, siempre respondemos "enviado" aunque el usuario no exista
            return PasswordResetResponse(
                success=True,
                message="Si el email existe, recibirás un código de recuperación",
                expires_in_minutes=15
            )
        
        # Verificar rate limiting
        rate_limiter = EmailVerificationRateLimiter(db)
        rate_check = rate_limiter.check_rate_limit(request.email)
        
        if not rate_check["allowed"]:
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "rate_limit_exceeded",
                    "message": rate_check["message"],
                    "blocked_until": rate_check["blocked_until"]
                }
            )
        
        # Enviar código de recuperación
        verification_service = VerificationCodeService(db)
        result = verification_service.send_password_reset_code(request.email)
        
        return PasswordResetResponse(
            success=True,
            message="Código de recuperación enviado a tu email",
            expires_in_minutes=result.get("expires_in_minutes", 15)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error enviando código de recuperación: {str(e)}"
        )

@router.post("/auth/verify-reset-code", response_model=PasswordResetResponse, tags=["auth"])
async def verify_reset_code(request: PasswordResetRequest, db = Depends(get_db)):
    """
    Verifica código de recuperación de contraseña
    """
    try:
        if not request.code:
            raise HTTPException(
                status_code=400,
                detail="Código requerido"
            )
        
        verification_service = VerificationCodeService(db)
        result = verification_service.verify_password_reset_code(request.email, request.code)
        
        if result["valid"]:
            # Generar token temporal para cambio de contraseña (válido 10 minutos)
            import uuid
            reset_token = str(uuid.uuid4())
            
            # Guardar token temporal en Firestore
            db.collection("password_reset_tokens").add({
                "email": request.email,
                "token": reset_token,
                "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10),
                "created_at": datetime.now(timezone.utc)
            })
            
            return PasswordResetResponse(
                success=True,
                message="Código verificado. Puedes cambiar tu contraseña.",
                reset_token=reset_token
            )
        else:
            raise HTTPException(
                status_code=400,
                detail=result["message"]
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error verificando código de recuperación: {str(e)}"
        )

@router.post("/auth/reset-password", response_model=PasswordResetResponse, tags=["auth"])
async def reset_password(request: PasswordResetRequest, db = Depends(get_db)):
    """
    Cambia contraseña usando token temporal (no requiere código de nuevo)
    """
    try:
        if not request.reset_token or not request.new_password:
            raise HTTPException(
                status_code=400,
                detail="Token de reset y nueva contraseña requeridos"
            )
        
        # Verificar token temporal en lugar de código
        now = datetime.now(timezone.utc)
        
        # Query simplificada para evitar índices compuestos
        tokens_query = (db.collection("password_reset_tokens")
                       .where("email", "==", request.email)
                       .where("token", "==", request.reset_token)
                       .limit(10))
        
        docs = list(tokens_query.stream())
        
        # Filtrar en memoria para evitar índices complejos
        valid_tokens = []
        for doc in docs:
            doc_data = doc.to_dict()
            expires_at = doc_data.get("expires_at")
            
            if hasattr(expires_at, "to_datetime"):
                expires_at = expires_at.to_datetime()
            
            if expires_at and expires_at > now:
                valid_tokens.append(doc)
                break
        
        if not valid_tokens:
            raise HTTPException(
                status_code=400,
                detail="Token de reset inválido o expirado"
            )
        
        token_doc = valid_tokens[0]
        
        # Token válido - cambiar contraseña en Firebase Auth
        try:
            firebase_user = auth.get_user_by_email(request.email)
            logger.info(f"Usuario encontrado en Firebase: {firebase_user.uid}")
            
            # Cambiar contraseña
            auth.update_user(firebase_user.uid, password=request.new_password)
            logger.info(f"Contraseña actualizada exitosamente para usuario {request.email}")
            
            # Eliminar token usado
            token_doc.reference.delete()
            logger.info(f"Token de reset eliminado para {request.email}")
            
            return PasswordResetResponse(
                success=True,
                message="Contraseña cambiada exitosamente"
            )
        except Exception as e:
            logger.error(f"Error cambiando contraseña para {request.email}: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Error cambiando contraseña: {str(e)}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error en cambio de contraseña: {str(e)}"
        )