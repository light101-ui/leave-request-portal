from django import forms

from .models import LeaveRequest


class LeaveRequestForm(forms.ModelForm):
    """Form an employee uses to apply for leave.

    The owning employee is supplied by the view (not the form) so the
    overlap check in ``clean`` can scope to the right person.
    """

    class Meta:
        model = LeaveRequest
        fields = ['leave_type', 'start_date', 'end_date', 'reason']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'reason': forms.Textarea(attrs={'rows': 3,
                                            'placeholder': 'Optional note for your manager'}),
        }

    def __init__(self, *args, employee=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.employee = employee

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_date')
        end = cleaned.get('end_date')

        if start and end and end < start:
            self.add_error('end_date', 'End date cannot be before the start date.')
            return cleaned

        if self.employee and start and end:
            overlap = (
                LeaveRequest.objects.filter(
                    employee=self.employee,
                    start_date__lte=end,
                    end_date__gte=start,
                )
                .exclude(status=LeaveRequest.Status.REJECTED)
            )
            if self.instance.pk:
                overlap = overlap.exclude(pk=self.instance.pk)
            if overlap.exists():
                self.add_error(
                    None,
                    'These dates overlap with an existing leave request.',
                )
        return cleaned


class DecisionForm(forms.Form):
    """Manager's approve/reject decision on a pending request."""

    DECISION_CHOICES = [
        (LeaveRequest.Status.APPROVED, 'Approve'),
        (LeaveRequest.Status.REJECTED, 'Reject'),
    ]
    decision = forms.ChoiceField(choices=DECISION_CHOICES)
    decision_note = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'Optional note'}),
    )
