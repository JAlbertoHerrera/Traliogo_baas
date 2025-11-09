import os
import ssl
import urllib3
import certifi
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from dotenv import load_dotenv

# Configurar SSL con certificados
os.environ['SSL_CERT_FILE'] = certifi.where()
os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()

# Deshabilitar advertencias SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Cargar variables de entorno
load_dotenv()

def test_sendgrid():
    message = Mail(
        from_email='carlos@trailogo.com',
        to_emails='krlosparra@gmail.com',
        subject='🚀 Email de prueba desde TrailioGo API',
        html_content='''
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <h2 style="color: #007bff;">¡Hola desde TrailioGo! 👋</h2>
            <p>Este es un email de prueba enviado desde tu API usando SendGrid.</p>
            
            <div style="background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0;">
                <h3>✅ Configuración exitosa</h3>
                <p>Tu sistema de emails está funcionando correctamente:</p>
                <ul>
                    <li>SendGrid configurado ✓</li>
                    <li>SSL certificates funcionando ✓</li>
                    <li>Dominio verificado ✓</li>
                    <li>API funcionando ✓</li>
                </ul>
            </div>
            
            <p>Ahora puedes usar los siguientes endpoints para enviar verificaciones:</p>
            <ul>
                <li><code>POST /api/v1/users/</code> - Crear usuario (envía automáticamente)</li>
                <li><code>POST /api/v1/auth/send-verification-email</code> - Enviar verificación</li>
                <li><code>POST /api/v1/auth/resend-verification</code> - Reenviar verificación</li>
            </ul>
            
            <p style="margin-top: 30px;">
                <strong>¡Tu sistema de verificación por email ya está listo! 🎉</strong>
            </p>
            
            <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">
            <p style="color: #666; font-size: 12px;">
                Email enviado desde TrailioGo API - Test de configuración SendGrid
            </p>
        </div>
        '''
    )
    
    try:
        sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
        response = sg.send(message)
        print(f"Status Code: {response.status_code}")
        print(f"Body: {response.body}")
        print(f"Headers: {response.headers}")
        
        if response.status_code == 202:
            print("✅ Email enviado exitosamente!")
        else:
            print(f"❌ Error: Código {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error enviando email: {e}")
        if hasattr(e, 'message'):
            print(f"Message: {e.message}")

if __name__ == "__main__":
    print("Testing SendGrid...")
    test_sendgrid()