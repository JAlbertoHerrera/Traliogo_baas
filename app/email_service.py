import os
import ssl
import urllib3
import certifi
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
import logging

# Configurar SSL con certificados
os.environ['SSL_CERT_FILE'] = certifi.where()
os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()

# Deshabilitar advertencias SSL para desarrollo
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self):
        self.api_key = os.getenv('SENDGRID_API_KEY')
        self.from_email = os.getenv('FROM_EMAIL', 'noreply@traliogo.com')
        
        if self.api_key:
            # Configurar SendGrid con manejo de SSL
            self.sg = SendGridAPIClient(api_key=self.api_key)
            # Configurar para manejar problemas de SSL en desarrollo
            self.sg.client.timeout = 60
        else:
            self.sg = None

    def send_verification_email(self, to_email: str, verification_link: str) -> bool:
        """
        Envía email de verificación usando SendGrid
        """
        if not self.sg:
            logger.warning("SendGrid not configured, skipping email send")
            print(f"ERROR: SendGrid API key not found. Check SENDGRID_API_KEY in .env")
            return False

        print(f"Attempting to send verification email to: {to_email}")
        print(f"From email: {self.from_email}")
        
        try:
            message = Mail(
                from_email=self.from_email,
                to_emails=to_email,
                subject='Verifica tu email - TrailoGo',
                html_content=f'''
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <h2>Verifica tu email</h2>
                    <p>Hola,</p>
                    <p>Gracias por registrarte en TrailoGo. Para completar tu registro, por favor verifica tu email haciendo clic en el botón de abajo:</p>
                    
                    <div style="text-align: center; margin: 30px 0;">
                        <a href="{verification_link}" 
                           style="background-color: #007bff; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">
                            Verificar Email
                        </a>
                    </div>
                    
                    <p>Si no puedes hacer clic en el botón, copia y pega este enlace en tu navegador:</p>
                    <p style="word-break: break-all; color: #007bff;">{verification_link}</p>
                    
                    <p>Este enlace expirará en 24 horas.</p>
                    
                    <p>Si no creaste esta cuenta, puedes ignorar este email.</p>
                    
                    <p>Saludos,<br>El equipo de TrailoGo</p>
                </div>
                '''
            )

            response = self.sg.send(message)
            print(f"SendGrid response status: {response.status_code}")
            print(f"SendGrid response body: {response.body}")
            print(f"SendGrid response headers: {response.headers}")
            
            logger.info(f"Verification email sent to {to_email}, status: {response.status_code}")
            return response.status_code == 202

        except Exception as e:
            print(f"ERROR sending email to {to_email}: {str(e)}")
            logger.error(f"Error sending verification email to {to_email}: {str(e)}")
            return False

    def send_simple_email(self, to_email: str, subject: str, content: str) -> bool:
        """
        Envía email simple
        """
        if not self.sg:
            logger.warning("SendGrid not configured, skipping email send")
            return False

        try:
            message = Mail(
                from_email=self.from_email,
                to_emails=to_email,
                subject=subject,
                html_content=content
            )

            response = self.sg.send(message)
            logger.info(f"Email sent to {to_email}, status: {response.status_code}")
            return response.status_code == 202

        except Exception as e:
            logger.error(f"Error sending email to {to_email}: {str(e)}")
            return False

    def send_verification_code_email(self, to_email: str, code: str) -> bool:
        """
        Envía email con código de verificación de 6 dígitos
        """
        if not self.sg:
            logger.warning("SendGrid not configured, skipping email send")
            print(f"ERROR: SendGrid API key not found. Check SENDGRID_API_KEY in .env")
            return False

        print(f"Attempting to send verification code to: {to_email}")
        print(f"Verification code: {code}")
        
        try:
            message = Mail(
                from_email=self.from_email,
                to_emails=to_email,
                subject='Tu código de verificación - TrailoGo',
                html_content=f'''
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
                    <div style="text-align: center; margin-bottom: 30px;">
                        <h1 style="color: #007bff;">TrailoGo</h1>
                        <h2>Código de Verificación</h2>
                    </div>
                    
                    <div style="background-color: #f8f9fa; padding: 30px; border-radius: 10px; text-align: center; margin: 30px 0;">
                        <h1 style="font-size: 48px; color: #007bff; margin: 0; letter-spacing: 8px; font-weight: bold;">
                            {code}
                        </h1>
                        <p style="color: #666; margin-top: 10px;">Tu código de verificación</p>
                    </div>
                    
                    <div style="padding: 20px; background-color: #fff3cd; border-radius: 5px; margin: 20px 0;">
                        <p style="margin: 0; color: #856404;">
                            <strong>⚠️ Importante:</strong><br>
                            • Este código expira en <strong>15 minutos</strong><br>
                            • No compartas este código con nadie<br>
                            • Si no solicitaste este código, ignora este email
                        </p>
                    </div>
                    
                    <p>Ingresa este código en la aplicación para verificar tu cuenta.</p>
                    
                    <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">
                    <p style="color: #666; font-size: 12px; text-align: center;">
                        Email enviado desde TrailoGo<br>
                        Si tienes problemas, contacta nuestro soporte.
                    </p>
                </div>
                '''
            )

            response = self.sg.send(message)
            print(f"SendGrid response status: {response.status_code}")
            
            logger.info(f"Verification code email sent to {to_email}, status: {response.status_code}")
            return response.status_code == 202

        except Exception as e:
            print(f"ERROR sending verification code to {to_email}: {str(e)}")
            logger.error(f"Error sending verification code to {to_email}: {str(e)}")
            return False

    def send_password_reset_code_email(self, to_email: str, code: str) -> bool:
        """
        Envía email con código para recuperación de contraseña
        """
        if not self.sg:
            logger.warning("SendGrid not configured, skipping email send")
            print(f"ERROR: SendGrid API key not found. Check SENDGRID_API_KEY in .env")
            return False

        print(f"Attempting to send password reset code to: {to_email}")
        print(f"Reset code: {code}")
        
        try:
            message = Mail(
                from_email=self.from_email,
                to_emails=to_email,
                subject='Recupera tu contraseña - TrailoGo',
                html_content=f'''
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
                    <div style="text-align: center; margin-bottom: 30px;">
                        <h1 style="color: #007bff;">TrailoGo</h1>
                        <h2>Recuperación de Contraseña</h2>
                    </div>
                    
                    <p>Hola,</p>
                    <p>Recibimos una solicitud para restablecer tu contraseña. Usa el siguiente código:</p>
                    
                    <div style="background-color: #f8f9fa; padding: 30px; border-radius: 10px; text-align: center; margin: 30px 0;">
                        <h1 style="font-size: 48px; color: #dc3545; margin: 0; letter-spacing: 8px; font-weight: bold;">
                            {code}
                        </h1>
                        <p style="color: #666; margin-top: 10px;">Tu código de recuperación</p>
                    </div>
                    
                    <div style="padding: 20px; background-color: #fff3cd; border-radius: 5px; margin: 20px 0;">
                        <p style="margin: 0; color: #856404;">
                            <strong>⚠️ Importante:</strong><br>
                            • Este código expira en <strong>15 minutos</strong><br>
                            • Si no solicitaste este cambio, ignora este email<br>
                            • Tu contraseña actual sigue siendo válida hasta que la cambies
                        </p>
                    </div>
                    
                    <div style="padding: 20px; background-color: #f8d7da; border-radius: 5px; margin: 20px 0;">
                        <p style="margin: 0; color: #721c24;">
                            <strong>🔒 Seguridad:</strong><br>
                            • No compartas este código con nadie<br>
                            • Solo funciona una vez<br>
                            • Si no fuiste tú, cambia tu contraseña inmediatamente
                        </p>
                    </div>
                    
                    <p>Ingresa este código en la aplicación para continuar con el restablecimiento de tu contraseña.</p>
                    
                    <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">
                    <p style="color: #666; font-size: 12px; text-align: center;">
                        Email enviado desde TrailoGo<br>
                        Si tienes problemas, contacta nuestro soporte.
                    </p>
                </div>
                '''
            )

            response = self.sg.send(message)
            print(f"SendGrid response status: {response.status_code}")
            
            logger.info(f"Password reset code email sent to {to_email}, status: {response.status_code}")
            return response.status_code == 202

        except Exception as e:
            print(f"ERROR sending password reset code to {to_email}: {str(e)}")
            logger.error(f"Error sending password reset code to {to_email}: {str(e)}")
            return False