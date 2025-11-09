from datetime import datetime, timezone, timedelta
from google.cloud import firestore
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class EmailVerificationRateLimiter:
    def __init__(self, db: firestore.Client):
        self.db = db
        self.collection_name = "verification_attempts"
        self.max_attempts = 3
        self.time_window_minutes = 1
        self.block_duration_minutes = 10

    def check_rate_limit(self, email: str) -> dict:
        """
        Verifica si el usuario puede enviar una nueva verificación
        Retorna dict con 'allowed', 'message', 'blocked_until'
        """
        now = datetime.now(timezone.utc)
        
        # Buscar registro de intentos para este email
        query = self.db.collection(self.collection_name).where("email", "==", email).limit(1)
        docs = list(query.stream())
        
        if not docs:
            # Primer intento
            self._create_attempt_record(email, now)
            return {
                "allowed": True,
                "message": "Primer intento permitido",
                "blocked_until": None,
                "attempts_remaining": self.max_attempts - 1
            }
        
        doc = docs[0]
        data = doc.to_dict()
        
        # Verificar si está bloqueado
        if data.get("blocked_until"):
            blocked_until = data["blocked_until"]
            if hasattr(blocked_until, "to_datetime"):
                blocked_until = blocked_until.to_datetime()
            
            if blocked_until > now:
                return {
                    "allowed": False,
                    "message": f"Usuario bloqueado hasta {blocked_until.isoformat()}",
                    "blocked_until": blocked_until.isoformat(),
                    "attempts_remaining": 0
                }
            else:
                # El bloqueo expiró, resetear
                self._reset_attempts(doc.reference, email, now)
                return {
                    "allowed": True,
                    "message": "Bloqueo expirado, primer intento después del reset",
                    "blocked_until": None,
                    "attempts_remaining": self.max_attempts - 1
                }
        
        # Verificar ventana de tiempo
        first_attempt = data["first_attempt"]
        if hasattr(first_attempt, "to_datetime"):
            first_attempt = first_attempt.to_datetime()
        
        time_diff = now - first_attempt
        
        if time_diff > timedelta(minutes=self.time_window_minutes):
            # Fuera de la ventana de tiempo, resetear
            self._reset_attempts(doc.reference, email, now)
            return {
                "allowed": True,
                "message": "Ventana de tiempo expirada, reiniciando contador",
                "blocked_until": None,
                "attempts_remaining": self.max_attempts - 1
            }
        
        # Dentro de la ventana de tiempo
        current_attempts = data.get("attempts", 0)
        
        if current_attempts >= self.max_attempts:
            # Alcanzó el límite, bloquear
            blocked_until = now + timedelta(minutes=self.block_duration_minutes)
            doc.reference.update({
                "blocked_until": blocked_until,
                "updated_at": now
            })
            
            return {
                "allowed": False,
                "message": f"Límite alcanzado. Bloqueado por {self.block_duration_minutes} minutos",
                "blocked_until": blocked_until.isoformat(),
                "attempts_remaining": 0
            }
        
        # Incrementar contador
        new_attempts = current_attempts + 1
        doc.reference.update({
            "attempts": new_attempts,
            "updated_at": now
        })
        
        attempts_remaining = self.max_attempts - new_attempts
        
        return {
            "allowed": True,
            "message": f"Intento {new_attempts} de {self.max_attempts}",
            "blocked_until": None,
            "attempts_remaining": attempts_remaining
        }

    def _create_attempt_record(self, email: str, timestamp: datetime):
        """Crea un nuevo registro de intentos"""
        try:
            self.db.collection(self.collection_name).add({
                "email": email,
                "attempts": 1,
                "first_attempt": timestamp,
                "created_at": timestamp,
                "updated_at": timestamp
            })
        except Exception as e:
            logger.error(f"Error creating attempt record for {email}: {str(e)}")

    def _reset_attempts(self, doc_ref, email: str, timestamp: datetime):
        """Resetea el contador de intentos"""
        try:
            doc_ref.update({
                "attempts": 1,
                "first_attempt": timestamp,
                "blocked_until": firestore.DELETE_FIELD,
                "updated_at": timestamp
            })
        except Exception as e:
            logger.error(f"Error resetting attempts for {email}: {str(e)}")

    def cleanup_expired_records(self):
        """Limpia registros antiguos (más de 24 horas)"""
        try:
            cutoff_time = datetime.now(timezone.utc) - timedelta(hours=24)
            
            query = self.db.collection(self.collection_name).where("created_at", "<", cutoff_time)
            docs = query.stream()
            
            deleted_count = 0
            for doc in docs:
                doc.reference.delete()
                deleted_count += 1
            
            logger.info(f"Cleaned up {deleted_count} expired verification attempt records")
            return deleted_count
        except Exception as e:
            logger.error(f"Error cleaning up expired records: {str(e)}")
            return 0