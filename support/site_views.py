from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .forms import SupportTicketCreateForm, SupportReplyForm
from .models import SupportTicket, SupportMessage


from django.core.paginator import Paginator

@login_required
def support_home(request):

    tickets_list = (
        SupportTicket.objects
        .filter(user=request.user)
        .prefetch_related('messages__sender')
        .order_by('-updated_at')
    )

    paginator = Paginator(tickets_list, 10)

    page_number = request.GET.get('page')
    tickets = paginator.get_page(page_number)

    context = {
        'tickets': tickets,
        'total_tickets': paginator.count,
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
            messages.success(request,'درخواست با موفقیت ثبت گردید')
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
        SupportTicket,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':

        if ticket.status == SupportTicket.Status.CLOSED:
            return redirect('ticket_detail', pk=ticket.pk)

        form = SupportReplyForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            with transaction.atomic():

                SupportMessage.objects.create(
                    ticket=ticket,
                    sender=request.user,
                    message=form.cleaned_data['message'],
                    attachment=form.cleaned_data.get('attachment'),
                )

                ticket.status = SupportTicket.Status.IN_PROGRESS
                ticket.save(update_fields=['status', 'updated_at'])

            return redirect('detail', pk=ticket.pk)

    else:
        form = SupportReplyForm()

    messages = ticket.messages.select_related('sender').all()

    return render(
        request,
        'ticket_detail.html',
        {
            'ticket': ticket,
            'messages': messages,
            'form': form,
        }
    )


@login_required
@require_POST
def support_ticket_close(request, pk):

    ticket = get_object_or_404(
        SupportTicket,
        pk=pk,
        user=request.user
    )

    if ticket.status != SupportTicket.Status.CLOSED:
        ticket.status = SupportTicket.Status.CLOSED
        ticket.save(update_fields=['status', 'updated_at'])

    messages.success(request, 'درخواست با موفقیت بسته شد')
    return redirect('user_ticket')

