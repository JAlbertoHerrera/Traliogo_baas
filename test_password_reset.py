import requests
import json

BASE_URL = "http://127.0.0.1:8080"

def test_forgot_password():
    """Probar solicitud de recuperación de contraseña"""
    print("🔐 Testing: Solicitud de recuperación de contraseña")
    
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/forgot-password",
        headers={'Content-Type': 'application/json'},
        json={'email': 'krlosparra@gmail.com'}
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    if response.status_code == 200:
        print("✅ Código de recuperación enviado!")
        return True
    else:
        print(f"❌ Error: {response.text}")
        return False

def test_verify_reset_code():
    """Probar verificación de código de recuperación"""
    print("\n🔍 Testing: Verificación de código de recuperación")
    
    code = input("Ingresa el código de recuperación que recibiste: ")
    
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/verify-reset-code",
        headers={'Content-Type': 'application/json'},
        json={
            'email': 'krlosparra@gmail.com',
            'code': code
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    if response.status_code == 200:
        print("✅ Código de recuperación verificado!")
        return code
    else:
        print(f"❌ Error verificando código: {response.text}")
        return None

def test_reset_password(code):
    """Probar cambio de contraseña"""
    print("\n🔄 Testing: Cambio de contraseña")
    
    new_password = input("Ingresa la nueva contraseña: ")
    
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/reset-password",
        headers={'Content-Type': 'application/json'},
        json={
            'email': 'krlosparra@gmail.com',
            'code': code,
            'new_password': new_password
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    if response.status_code == 200:
        print("✅ Contraseña cambiada exitosamente!")
        return True
    else:
        print(f"❌ Error cambiando contraseña: {response.text}")
        return False

if __name__ == "__main__":
    print("🚀 Probando sistema de recuperación de contraseña\n")
    
    # Paso 1: Solicitar código de recuperación
    if test_forgot_password():
        print("\n📧 Revisa tu email para obtener el código de recuperación (color rojo)")
        
        # Paso 2: Verificar código
        verified_code = test_verify_reset_code()
        
        if verified_code:
            # Paso 3: Cambiar contraseña
            test_reset_password(verified_code)
    else:
        print("❌ No se pudo enviar el código de recuperación")