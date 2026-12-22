
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404

from .forms import SupportTicketCreateForm
from .models import SupportTicket, SupportMessage


@login_required
def support_home(request):
    tickets = (
        SupportTicket.objects
        .filter(user=request.user)
        .prefetch_related('messages__sender')
        .order_by('-updated_at')
    )

    context = {
        'tickets': tickets,
        'total_tickets': tickets.count(),
    }

    return render(request, 'user_ticket.html', context)


@login_required
def support_ticket_create(request):

    if request.method == 'POST':
        form = SupportTicketCreateForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():
            with transaction.atomic():

                ticket = SupportTicket.objects.create(
                    user=request.user,
                    subject=form.cleaned_data['subject'],
                    topic=form.cleaned_data['topic'],
                )

                SupportMessage.objects.create(
                    ticket=ticket,
                    sender=request.user,
                    message=form.cleaned_data['message'],
                    attachment=form.cleaned_data.get('attachment'),
                )

            return redirect('user_ticket')

    else:
        form = SupportTicketCreateForm()

    return render(
        request,
        'create_ticket.html',
        {'form': form}
    )


@login_required
def support_ticket_detail(request, pk):

    ticket = get_object_or_404(
        SupportTicket.objects.prefetch_related('messages__sender'),
        pk=pk,
        user=request.user
    )

    messages = ticket.messages.select_related('sender').all()

    return render(
        request,
        'ticket_detail.html',
        {
            'ticket': ticket,
            'messages': messages,
        }
    )

