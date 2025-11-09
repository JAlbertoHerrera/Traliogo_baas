import requests
import json

BASE_URL = "http://127.0.0.1:8080"

def test_login_unverified_user():
    """Probar login con usuario no verificado (debería enviar código automáticamente)"""
    print("🔐 Testing: Login con usuario no verificado")
    
    # Usar un email de prueba que no esté verificado
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/login",
        headers={'Content-Type': 'application/json'},
        json={'email': 'test@example.com'}  # Email que no existe
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 404:
        print("✅ Usuario no encontrado (correcto)")
        return
    
    data = response.json()
    print(f"Response: {data}")
    
    if not data['email_verified']:
        if "Te enviamos un código" in data['message']:
            print("✅ Login envió código automáticamente!")
        else:
            print(f"❌ Login no envió código: {data['message']}")
    else:
        print("✅ Usuario ya verificado")

def test_login_with_existing_user():
    """Probar login con krlosparra@gmail.com que ya está verificado"""
    print("\n🔐 Testing: Login con usuario verificado")
    
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/login",
        headers={'Content-Type': 'application/json'},
        json={'email': 'krlosparra@gmail.com'}
    )
    
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Response: {data}")
    
    if data['success'] and data['email_verified']:
        print("✅ Login exitoso para usuario verificado!")
    else:
        print(f"❌ Login falló: {data['message']}")

if __name__ == "__main__":
    print("🚀 Probando flujo de login con verificación automática\n")
    
    test_login_unverified_user()
    test_login_with_existing_user()