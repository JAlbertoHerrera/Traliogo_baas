from fastapi import APIRouter, Depends, HTTPException, Query
from google.cloud import firestore
from datetime import datetime, timezone
from ..deps import get_db, auth_dependency
from ..models import UserIn, UserOut
from ..rate_limiter import EmailVerificationRateLimiter
from ..verification_service import VerificationCodeService
import firebase_admin
from firebase_admin import auth
import os

router = APIRouter()

def _doc_to_dict(doc):
    d = doc.to_dict() or {}
    d["id"] = doc.id
    for k in ("ts", "createdAt", "updatedAt"):
        v = d.get(k)
        try:
            if hasattr(v, "to_datetime"):
                d[k] = v.to_datetime().isoformat()
            elif hasattr(v, "isoformat"):
                d[k] = v.isoformat()
        except Exception:
            pass
    return d

@router.get("/", response_model=dict)
@router.get("", response_model=dict)
def list_users(email: str | None = Query(default=None),
               limit: int = Query(default=20, ge=1, le=100),
               db: firestore.Client = Depends(get_db),
               _=Depends(auth_dependency)):
    q = db.collection("users")
    if email:
        q = q.where("email","==", email)
    q = q.limit(limit)
    docs = q.stream()
    items = [_doc_to_dict(d) for d in docs]
    return {"items": items}

@router.post("/", response_model=UserOut, status_code=201)
@router.post("", response_model=UserOut, status_code=201)
def create_user(payload: UserIn,
                db: firestore.Client = Depends(get_db),
                _=Depends(auth_dependency)):
    # Verificar si el email ya existe
    existing_users = db.collection("users").where("email", "==", payload.email).limit(1).stream()
    if any(existing_users):
        raise HTTPException(status_code=409, detail="email_already_exists")
    
    data = payload.model_dump()
    data["createdAt"] = data.get("createdAt") or datetime.now(timezone.utc)
    data["emailVerified"] = False  # Nuevo usuario no verificado
    
    # Crear usuario en Firestore
    ref = db.collection("users").add(data)[1]
    user_data = _doc_to_dict(ref.get())
    
    # Enviar email de verificación automáticamente con rate limiting
    try:
        # Verificar rate limiting para email de verificación
        rate_limiter = EmailVerificationRateLimiter(db)
        rate_check = rate_limiter.check_rate_limit(payload.email)
        
        if rate_check["allowed"]:
            # Enviar código de verificación de 6 dígitos
            verification_service = VerificationCodeService(db)
            result = verification_service.send_verification_code(payload.email)
            
            if result["success"]:
                print(f"Verification code sent successfully to {payload.email}")
            else:
                print(f"Failed to send verification code to {payload.email}: {result['message']}")
        else:
            print(f"Rate limit exceeded for {payload.email}, verification code not sent")
        
    except Exception as e:
        # No fallar la creación si el email no se puede enviar
        print(f"Error sending verification email: {str(e)}")
    
    return user_data

@router.get("/{doc_id}", response_model=UserOut)
def get_user(doc_id: str,
             db: firestore.Client = Depends(get_db),
             _=Depends(auth_dependency)):
    doc = db.collection("users").document(doc_id).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="not_found")
    return _doc_to_dict(doc)

@router.put("/{doc_id}", response_model=UserOut)
def update_user(doc_id: str, patch: dict,
                db: firestore.Client = Depends(get_db),
                _=Depends(auth_dependency)):
    ref = db.collection("users").document(doc_id)
    if not ref.get().exists:
        raise HTTPException(status_code=404, detail="not_found")
    ref.set(patch, merge=True)
    return _doc_to_dict(ref.get())

@router.delete("/{doc_id}", status_code=204)
def delete_user(doc_id: str,
                db: firestore.Client = Depends(get_db),
                _=Depends(auth_dependency)):
    db.collection("users").document(doc_id).delete()
    return
