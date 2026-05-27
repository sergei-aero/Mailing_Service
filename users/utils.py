from django.core.signing import Signer
from django.core.mail import send_mail
from django.conf import settings
from django.urls import reverse

signer = Signer()

def send_verification_email(user):
    signed_value = signer.sign(user.pk)  # подписываем id пользователя
    verification_url = reverse('users:verify_email', args=[signed_value])
    full_url = f'http://127.0.0.1:8000{verification_url}'
    subject = 'Подтверждение регистрации'
    message = f'Перейдите по ссылке для подтверждения: {full_url}'
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])