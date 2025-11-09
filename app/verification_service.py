import random
import string
from datetime import datetime, timezone, timedelta
from google.cloud import firestore
from typing import Optional
import logging
from .email_service import EmailService

logger = logging.getLogger(__name__)

class VerificationCodeService:
    def __init__(self, db: firestore.Client):
        self.db = db
        self.collection_name = "verification_codes"
        self.code_length = 6
        self.expiry_minutes = 15

    def generate_code(self) -> str:
        """Genera un código de 6 dígitos"""
        return ''.join(random.choices(string.digits, k=self.code_length))

    def send_verification_code(self, email: str) -> dict:
        """
        Genera y envía un código de verificación por email
        """
        try:
            # Generar código
            code = self.generate_code()
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=self.expiry_minutes)
            
            # Guardar en Firestore
            self.db.collection(self.collection_name).add({
                "email": email,
                "code": code,
                "expires_at": expires_at,
                "used": False,
                "created_at": datetime.now(timezone.utc)
            })
            
            # Enviar email
            email_service = EmailService()
            email_sent = email_service.send_verification_code_email(email, code)
            
            return {
                "success": True,
                "code_sent": email_sent,
                "expires_in_minutes": self.expiry_minutes,
                "message": f"Código de verificación enviado a {email}"
            }
            
        except Exception as e:
            logger.error(f"Error sending verification code to {email}: {str(e)}")
            return {
                "success": False,
                "code_sent": False,
                "message": f"Error enviando código: {str(e)}"
            }

    def verify_code(self, email: str, code: str) -> dict:
        """
        Verifica si el código es válido
        """
        try:
            now = datetime.now(timezone.utc)
            
            # Query simplificada para evitar índices compuestos
            # Buscar por email y código primero
            query = (self.db.collection(self.collection_name)
                    .where("email", "==", email)
                    .where("code", "==", code)
                    .limit(10))  # Aumentar límite para filtrar en memoria
            
            docs = list(query.stream())
            
            # Filtrar en memoria para evitar índices complejos
            valid_docs = []
            for doc in docs:
                doc_data = doc.to_dict()
                
                # Verificar que no esté usado
                if doc_data.get("used", False):
                    continue
                
                # Verificar que no esté expirado
                expires_at = doc_data.get("expires_at")
                if hasattr(expires_at, "to_datetime"):
                    expires_at = expires_at.to_datetime()
                
                if expires_at and expires_at > now:
                    valid_docs.append(doc)
                    break
            
            if not valid_docs:
                return {
                    "valid": False,
                    "message": "Código inválido o expirado"
                }
            
            # Marcar como usado
            doc = valid_docs[0]
            doc.reference.update({
                "used": True,
                "verified_at": now
            })
            
            return {
                "valid": True,
                "message": "Código verificado exitosamente"
            }
            
        except Exception as e:
            logger.error(f"Error verifying code for {email}: {str(e)}")
            return {
                "valid": False,
                "message": f"Error verificando código: {str(e)}"
            }

    def cleanup_expired_codes(self) -> int:
        """
        Limpia códigos expirados
        """
        try:
            cutoff_time = datetime.now(timezone.utc) - timedelta(hours=24)
            
            query = self.db.collection(self.collection_name).where("created_at", "<", cutoff_time)
            docs = query.stream()
            
            deleted_count = 0
            for doc in docs:
                doc.reference.delete()
                deleted_count += 1
            
            logger.info(f"Cleaned up {deleted_count} expired verification codes")
            return deleted_count
        except Exception as e:
            logger.error(f"Error cleaning up expired codes: {str(e)}")
            return 0

    def send_password_reset_code(self, email: str) -> dict:
        """
        Genera y envía un código de recuperación de contraseña
        """
        try:
            # Generar código
            code = self.generate_code()
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=self.expiry_minutes)
            
            # Guardar en Firestore con tipo "password_reset"
            self.db.collection(self.collection_name).add({
                "email": email,
                "code": code,
                "type": "password_reset",  # Diferenciamos del tipo de verificación normal
                "expires_at": expires_at,
                "used": False,
                "created_at": datetime.now(timezone.utc)
            })
            
            # Enviar email
            email_service = EmailService()
            email_sent = email_service.send_password_reset_code_email(email, code)
            
            return {
                "success": True,
                "code_sent": email_sent,
                "expires_in_minutes": self.expiry_minutes,
                "message": f"Código de recuperación enviado a {email}"
            }
            
        except Exception as e:
            logger.error(f"Error sending password reset code to {email}: {str(e)}")
            return {
                "success": False,
                "code_sent": False,
                "message": f"Error enviando código de recuperación: {str(e)}"
            }

    def verify_password_reset_code(self, email: str, code: str) -> dict:
        """
        Verifica si el código de recuperación es válido
        """
        try:
            now = datetime.now(timezone.utc)
            
            # Buscar código de recuperación de contraseña
            query = (self.db.collection(self.collection_name)
                    .where("email", "==", email)
                    .where("code", "==", code)
                    .where("type", "==", "password_reset")
                    .limit(10))
            
            docs = list(query.stream())
            
            # Filtrar en memoria
            valid_docs = []
            for doc in docs:
                doc_data = doc.to_dict()
                
                # Verificar que no esté usado
                if doc_data.get("used", False):
                    continue
                
                # Verificar que no esté expirado
                expires_at = doc_data.get("expires_at")
                if hasattr(expires_at, "to_datetime"):
                    expires_at = expires_at.to_datetime()
                
                if expires_at and expires_at > now:
                    valid_docs.append(doc)
                    break
            
            if not valid_docs:
                return {
                    "valid": False,
                    "message": "Código de recuperación inválido o expirado"
                }
            
            # Marcar como usado
            doc = valid_docs[0]
            doc.reference.update({
                "used": True,
                "verified_at": now
            })
            
            return {
                "valid": True,
                "message": "Código de recuperación verificado exitosamente"
            }
            
        except Exception as e:
            logger.error(f"Error verifying password reset code for {email}: {str(e)}")
            return {
                "valid": False,
                "message": f"Error verificando código de recuperación: {str(e)}"
            }