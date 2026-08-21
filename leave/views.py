from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import DecisionForm, LeaveRequestForm
from .models import LeaveRequest


def is_manager(user):
    """Managers are staff users (or anyone in the 'Managers' group)."""
    return user.is_authenticated and (
        user.is_staff or user.groups.filter(name='Managers').exists()
    )


@login_required
def apply_leave(request):
    if request.method == 'POST':
        form = LeaveRequestForm(request.POST, employee=request.user)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.employee = request.user
            leave.save()
            messages.success(request, 'Your leave request has been submitted.')
            return redirect('leave_history')
    else:
        form = LeaveRequestForm(employee=request.user)

    return render(request, 'leave/apply_leave.html', {'form': form})


@login_required
def leave_history(request):
    requests = LeaveRequest.objects.filter(employee=request.user)
    return render(
        request,
        'leave/leave_history.html',
        {'requests': requests, 'is_manager': is_manager(request.user)},
    )


@login_required
@user_passes_test(is_manager)
def approval_queue(request):
    pending = (
        LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING)
        .select_related('employee')
    )
    return render(
        request,
        'leave/approval_queue.html',
        {'pending': pending, 'decision_form': DecisionForm()},
    )


@login_required
@user_passes_test(is_manager)
def review_request(request, pk):
    leave = get_object_or_404(LeaveRequest, pk=pk)

    if request.method != 'POST':
        return redirect('approval_queue')

    if leave.status != LeaveRequest.Status.PENDING:
        messages.warning(request, 'That request has already been reviewed.')
        return redirect('approval_queue')

    form = DecisionForm(request.POST)
    if form.is_valid():
        leave.status = form.cleaned_data['decision']
        leave.decision_note = form.cleaned_data['decision_note']
        leave.reviewed_by = request.user
        leave.reviewed_at = timezone.now()
        leave.save(update_fields=[
            'status', 'decision_note', 'reviewed_by', 'reviewed_at', 'updated_at',
        ])
        messages.success(
            request,
            f'Request {leave.get_status_display().lower()} for {leave.employee}.',
        )
    else:
        messages.error(request, 'Invalid decision submitted.')

    return redirect('approval_queue')
