from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from .models import Client, Message, Mailing, MailingAttempt
from .forms import ClientForm, MessageForm, MailingForm

# --- Главная страница со статистикой ---
def index(request):
    total_mailings = Mailing.objects.count()
    active_mailings = Mailing.objects.filter(status='Запущена').count()
    unique_clients = Client.objects.count()  # количество уникальных получателей
    context = {
        'total_mailings': total_mailings,
        'active_mailings': active_mailings,
        'unique_clients': unique_clients,
    }
    return render(request, 'mailings/index.html', context)

# --- CRUD для клиентов ---
class ClientListView(ListView):
    model = Client
    template_name = 'mailings/client_list.html'
    context_object_name = 'clients'

class ClientCreateView(CreateView):
    model = Client
    form_class = ClientForm
    template_name = 'mailings/client_form.html'
    success_url = reverse_lazy('mailings:client_list')

    def form_valid(self, form):
        messages.success(self.request, 'Клиент успешно добавлен.')
        return super().form_valid(form)

class ClientUpdateView(UpdateView):
    model = Client
    form_class = ClientForm
    template_name = 'mailings/client_form.html'
    success_url = reverse_lazy('mailings:client_list')

class ClientDeleteView(DeleteView):
    model = Client
    template_name = 'mailings/client_confirm_delete.html'
    success_url = reverse_lazy('mailings:client_list')

# --- CRUD для сообщений ---
class MessageListView(ListView):
    model = Message
    template_name = 'mailings/message_list.html'
    context_object_name = 'messages'

class MessageCreateView(CreateView):
    model = Message
    form_class = MessageForm
    template_name = 'mailings/message_form.html'
    success_url = reverse_lazy('mailings:message_list')

class MessageUpdateView(UpdateView):
    model = Message
    form_class = MessageForm
    template_name = 'mailings/message_form.html'
    success_url = reverse_lazy('mailings:message_list')

class MessageDeleteView(DeleteView):
    model = Message
    template_name = 'mailings/message_confirm_delete.html'
    success_url = reverse_lazy('mailings:message_list')

# --- CRUD для рассылок ---
class MailingListView(ListView):
    model = Mailing
    template_name = 'mailings/mailing_list.html'
    context_object_name = 'mailings'

class MailingCreateView(CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = 'mailings/mailing_form.html'
    success_url = reverse_lazy('mailings:mailing_list')

class MailingUpdateView(UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = 'mailings/mailing_form.html'
    success_url = reverse_lazy('mailings:mailing_list')

class MailingDeleteView(DeleteView):
    model = Mailing
    template_name = 'mailings/mailing_confirm_delete.html'
    success_url = reverse_lazy('mailings:mailing_list')

class MailingDetailView(DetailView):
    model = Mailing
    template_name = 'mailings/mailing_detail.html'
    context_object_name = 'mailing'

# --- Ручная отправка рассылки (по требованию) ---
def send_mailing_manually(request, pk):
    mailing = get_object_or_404(Mailing, pk=pk)
    recipients = mailing.recipients.all()
    message_obj = mailing.message
    success_count = 0
    for client in recipients:
        try:
            send_mail(
                subject=message_obj.subject,
                message=message_obj.body,
                from_email=settings.DEFAULT_FROM_EMAIL,  # нужно добавить в settings
                recipient_list=[client.email],
                fail_silently=False,
            )
            MailingAttempt.objects.create(
                status='Успешно',
                server_response='Письмо отправлено',
                mailing=mailing
            )
            success_count += 1
        except Exception as e:
            MailingAttempt.objects.create(
                status='Не успешно',
                server_response=str(e),
                mailing=mailing
            )
    messages.success(request, f'Рассылка выполнена. Успешно: {success_count}, всего: {recipients.count()}')
    # Если статус рассылки был "Создана", меняем на "Запущена"
    if mailing.status == 'Создана':
        mailing.status = 'Запущена'
        mailing.save()
    return redirect('mailings:mailing_detail', pk=pk)