from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from mailings.models import Mailing, MailingAttempt

class Command(BaseCommand):
    help = 'Отправляет рассылку по её ID'

    def add_arguments(self, parser):
        parser.add_argument('mailing_id', type=int, help='ID рассылки')

    def handle(self, *args, **options):
        mailing_id = options['mailing_id']
        try:
            mailing = Mailing.objects.get(pk=mailing_id)
        except Mailing.DoesNotExist:
            self.stderr.write(f'Рассылка с ID {mailing_id} не найдена')
            return

        recipients = mailing.recipients.all()
        message_obj = mailing.message
        success = 0
        for client in recipients:
            try:
                send_mail(
                    subject=message_obj.subject,
                    message=message_obj.body,
                    from_email=None,  # используется DEFAULT_FROM_EMAIL
                    recipient_list=[client.email],
                )
                MailingAttempt.objects.create(status='Успешно', server_response='ОК', mailing=mailing)
                success += 1
            except Exception as e:
                MailingAttempt.objects.create(status='Не успешно', server_response=str(e), mailing=mailing)

        self.stdout.write(f'Отправлено {success} из {recipients.count()} писем')
        if mailing.status == 'Создана':
            mailing.status = 'Запущена'
            mailing.save()