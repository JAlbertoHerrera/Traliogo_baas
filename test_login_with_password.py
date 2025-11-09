import requests
import json

BASE_URL = "http://127.0.0.1:8080"

def test_login_with_password():
    """Probar login con validación de contraseña + 2FA"""
    print("🔐 Testing: Login con validación de contraseña + 2FA")
    
    # Probar con la contraseña que acabamos de cambiar
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/login-with-password",
        headers={'Content-Type': 'application/json'},
        json={
            'email': 'krlosparra@gmail.com',
            'password': 'TestPassword123#'
        }
    )
    
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Response: {data}")
    
    if response.status_code == 200 and "Contraseña válida" in data.get('message', ''):
        print("✅ Contraseña validada correctamente!")
        print("✅ Código 2FA enviado!")
        print("\n📧 Revisa tu email para obtener el código de 6 dígitos")
        return True
    elif response.status_code == 401:
        print("❌ Contraseña incorrecta")
        return False
    else:
        print(f"❌ Error: {data}")
        return False

def test_login_wrong_password():
    """Probar login con contraseña incorrecta"""
    print("\n🔐 Testing: Login con contraseña incorrecta")
    
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/login-with-password",
        headers={'Content-Type': 'application/json'},
        json={
            'email': 'krlosparra@gmail.com',
            'password': 'WrongPassword123#'
        }
    )
    
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Response: {data}")
    
    if response.status_code == 401:
        print("✅ Contraseña incorrecta rechazada correctamente")
        return True
    else:
        print("❌ Debería haber rechazado la contraseña incorrecta")
        return False

if __name__ == "__main__":
    print("🚀 Probando sistema de login con validación de contraseña\n")
    
    # Paso 1: Login con contraseña correcta
    if test_login_with_password():
        print("\n✅ Test de contraseña correcta pasó")
    else:
        print("\n❌ Test de contraseña correcta falló")
    
    # Paso 2: Login con contraseña incorrecta
    if test_login_wrong_password():
        print("\n✅ Test de contraseña incorrecta pasó")
    else:
        print("\n❌ Test de contraseña incorrecta falló")