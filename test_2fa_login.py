import requests
import json

BASE_URL = "http://127.0.0.1:8080"

def test_2fa_login():
    """Probar login con 2FA - siempre requiere código"""
    print("🔐 Testing: Login con 2FA (siempre requiere código)")
    
    # Paso 1: Intentar login inicial
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/login",
        headers={'Content-Type': 'application/json'},
        json={'email': 'krlosparra@gmail.com'}
    )
    
    print(f"Paso 1 - Status Code: {response.status_code}")
    data = response.json()
    print(f"Paso 1 - Response: {data}")
    
    if data['success'] == False and "Código de verificación enviado" in data['message']:
        print("✅ Login envió código automáticamente (2FA)")
        print("\n📧 Revisa tu email para obtener el código de 6 dígitos")
        return True
    else:
        print("❌ Login no funcionó como esperado")
        return False

def test_complete_login():
    """Completar login con código de verificación"""
    print("\n🔍 Testing: Completar login con código")
    
    code = input("Ingresa el código que recibiste por email: ")
    
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/complete-login",
        headers={'Content-Type': 'application/json'},
        json={
            'email': 'krlosparra@gmail.com',
            'code': code
        }
    )
    
    print(f"Paso 2 - Status Code: {response.status_code}")
    data = response.json()
    print(f"Paso 2 - Response: {data}")
    
    if data.get('success') and data.get('token'):
        print("✅ Login 2FA completado exitosamente!")
        print(f"Token recibido: {data['token'][:50]}...")
        return True
    else:
        print(f"❌ Error completando login: {data.get('message', 'Unknown error')}")
        return False

if __name__ == "__main__":
    print("🚀 Probando sistema de login con 2FA\n")
    
    # Paso 1: Login inicial (envía código)
    if test_2fa_login():
        # Paso 2: Completar login con código
        test_complete_login()
    else:
        print("❌ No se pudo iniciar el flujo de 2FA")