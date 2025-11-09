import requests
import json

BASE_URL = "http://127.0.0.1:8080"

def test_send_code():
    """Probar envío de código de verificación"""
    print("🧪 Testing: Envío de código de verificación")
    
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/send-code",
        headers={'Content-Type': 'application/json'},
        json={'email': 'krlosparra@gmail.com'}
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    if response.status_code == 200:
        print("✅ Código enviado exitosamente!")
        return True
    else:
        print(f"❌ Error enviando código: {response.text}")
        return False

def test_verify_code():
    """Probar verificación de código (necesitarás ingresar el código del email)"""
    print("\n🧪 Testing: Verificación de código")
    
    code = input("Ingresa el código que recibiste por email: ")
    
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/verify-code",
        headers={'Content-Type': 'application/json'},
        json={
            'email': 'krlosparra@gmail.com',
            'code': code
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    if response.status_code == 200:
        print("✅ Código verificado exitosamente!")
        return True
    else:
        print(f"❌ Error verificando código: {response.text}")
        return False

if __name__ == "__main__":
    print("🚀 Probando sistema de códigos de verificación\n")
    
    # Paso 1: Enviar código
    if test_send_code():
        print("\n📧 Revisa tu email para obtener el código de 6 dígitos")
        
        # Paso 2: Verificar código
        test_verify_code()
    else:
        print("❌ No se pudo enviar el código")