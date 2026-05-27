from django.db.models import Count, Q
from .models import MailingAttempt
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from .models import Client, Message, Mailing, MailingAttempt
from .forms import ClientForm, MessageForm, MailingForm
from django.views.decorators.cache import cache_page

# ===================== МИКСИН ДЛЯ ПРОВЕРКИ ПРАВ =====================
class OwnerRequiredMixin(LoginRequiredMixin):
    """
    Миксин для проверки прав доступа к объекту:
    - Обычный пользователь может редактировать/удалять только свои объекты.
    - Менеджер может просматривать любые объекты, но не может редактировать/удалять чужие.
    (Для редактирования/удаления своих объектов – разрешено.)
    """
    def dispatch(self, request, *args, **kwargs):
        obj = self.get_object()
        user = request.user
        # Если объект не имеет владельца (owner) – пропускаем (на всякий случай)
        if hasattr(obj, 'owner'):
            if obj.owner != user and user.profile.role != 'manager':
                messages.error(request, 'У вас нет прав на изменение/удаление этого объекта.')
                return redirect(self.success_url)
            # Менеджер не может изменять/удалять чужие объекты
            if user.profile.role == 'manager' and obj.owner != user:
                messages.error(request, 'Менеджеры не могут редактировать или удалять чужие объекты.')
                return redirect(self.success_url)
        return super().dispatch(request, *args, **kwargs)

# ===================== ГЛАВНАЯ СТРАНИЦА =====================
def index(request):
    user = request.user
    if user.is_authenticated:
        if user.profile.role == 'manager':
            total_mailings = Mailing.objects.count()
            active_mailings = Mailing.objects.filter(status='Запущена').count()
            unique_clients = Client.objects.count()
        else:
            total_mailings = Mailing.objects.filter(owner=user).count()
            active_mailings = Mailing.objects.filter(owner=user, status='Запущена').count()
            unique_clients = Client.objects.filter(owner=user).count()
    else:
        total_mailings = 0
        active_mailings = 0
        unique_clients = 0
    context = {
        'total_mailings': total_mailings,
        'active_mailings': active_mailings,
        'unique_clients': unique_clients,
    }
    return render(request, 'mailings/index.html', context)

@cache_page(60 * 5)
def statistics(request):
    # Только авторизованные пользователи
    if not request.user.is_authenticated:
        return redirect('users:login')

    user = request.user
    # Если менеджер – видит все рассылки, иначе – только свои
    if user.profile.role == 'manager':
        mailings = Mailing.objects.all()
    else:
        mailings = Mailing.objects.filter(owner=user)

    # Все попытки, относящиеся к этим рассылкам
    attempts = MailingAttempt.objects.filter(mailing__in=mailings)

    total_attempts = attempts.count()
    successful = attempts.filter(status='Успешно').count()
    failed = attempts.filter(status='Не успешно').count()
    total_sent_messages = successful  # каждое успешное письмо = одно отправленное сообщение

    context = {
        'total_attempts': total_attempts,
        'successful': successful,
        'failed': failed,
        'total_sent_messages': total_sent_messages,
    }
    return render(request, 'mailings/statistics.html', context)

# ===================== CRUD ДЛЯ КЛИЕНТОВ =====================
class ClientListView(LoginRequiredMixin, ListView):
    model = Client
    template_name = 'mailings/client_list.html'
    context_object_name = 'clients'

    def get_queryset(self):
        user = self.request.user
        if user.profile.role == 'manager':
            return Client.objects.all()
        return Client.objects.filter(owner=user)

class ClientCreateView(LoginRequiredMixin, CreateView):
    model = Client
    form_class = ClientForm
    template_name = 'mailings/client_form.html'
    success_url = reverse_lazy('mailings:client_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, 'Клиент успешно добавлен.')
        return super().form_valid(form)

class ClientUpdateView(OwnerRequiredMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = 'mailings/client_form.html'
    success_url = reverse_lazy('mailings:client_list')

class ClientDeleteView(OwnerRequiredMixin, DeleteView):
    model = Client
    template_name = 'mailings/client_confirm_delete.html'
    success_url = reverse_lazy('mailings:client_list')

# ===================== CRUD ДЛЯ СООБЩЕНИЙ =====================
class MessageListView(LoginRequiredMixin, ListView):
    model = Message
    template_name = 'mailings/message_list.html'
    context_object_name = 'messages'

    def get_queryset(self):
        user = self.request.user
        if user.profile.role == 'manager':
            return Message.objects.all()
        return Message.objects.filter(owner=user)

class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = 'mailings/message_form.html'
    success_url = reverse_lazy('mailings:message_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, 'Сообщение успешно добавлено.')
        return super().form_valid(form)

class MessageUpdateView(OwnerRequiredMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = 'mailings/message_form.html'
    success_url = reverse_lazy('mailings:message_list')

class MessageDeleteView(OwnerRequiredMixin, DeleteView):
    model = Message
    template_name = 'mailings/message_confirm_delete.html'
    success_url = reverse_lazy('mailings:message_list')

# ===================== CRUD ДЛЯ РАССЫЛОК =====================
class MailingListView(LoginRequiredMixin, ListView):
    model = Mailing
    template_name = 'mailings/mailing_list.html'
    context_object_name = 'mailings'

    def get_queryset(self):
        user = self.request.user
        if user.profile.role == 'manager':
            return Mailing.objects.all()
        return Mailing.objects.filter(owner=user)

class MailingCreateView(LoginRequiredMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = 'mailings/mailing_form.html'
    success_url = reverse_lazy('mailings:mailing_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, 'Рассылка успешно создана.')
        return super().form_valid(form)

class MailingUpdateView(OwnerRequiredMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = 'mailings/mailing_form.html'
    success_url = reverse_lazy('mailings:mailing_list')

class MailingDeleteView(OwnerRequiredMixin, DeleteView):
    model = Mailing
    template_name = 'mailings/mailing_confirm_delete.html'
    success_url = reverse_lazy('mailings:mailing_list')

class MailingDetailView(LoginRequiredMixin, DetailView):
    model = Mailing
    template_name = 'mailings/mailing_detail.html'
    context_object_name = 'mailing'

    def get_queryset(self):
        user = self.request.user
        if user.profile.role == 'manager':
            return Mailing.objects.all()
        return Mailing.objects.filter(owner=user)

# ===================== РУЧНАЯ ОТПРАВКА РАССЫЛКИ =====================
def send_mailing_manually(request, pk):
    mailing = get_object_or_404(Mailing, pk=pk)
    # Проверка прав: пользователь должен быть владельцем или менеджером (менеджер может отправлять?)
    user = request.user
    if mailing.owner != user and user.profile.role != 'manager':
        messages.error(request, 'У вас нет прав на отправку этой рассылки.')
        return redirect('mailings:mailing_detail', pk=pk)

    recipients = mailing.recipients.all()
    message_obj = mailing.message
    success_count = 0
    for client in recipients:
        try:
            send_mail(
                subject=message_obj.subject,
                message=message_obj.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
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
    if mailing.status == 'Создана':
        mailing.status = 'Запущена'
        mailing.save()
    return redirect('mailings:mailing_detail', pk=pk)