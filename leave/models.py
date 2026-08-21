from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class LeaveRequest(models.Model):
    """A single leave request submitted by an employee."""

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    class LeaveType(models.TextChoices):
        ANNUAL = 'ANNUAL', 'Annual leave'
        SICK = 'SICK', 'Sick leave'
        PERSONAL = 'PERSONAL', 'Personal leave'
        UNPAID = 'UNPAID', 'Unpaid leave'

    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='leave_requests',
    )
    leave_type = models.CharField(
        max_length=20,
        choices=LeaveType.choices,
        default=LeaveType.ANNUAL,
    )
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )

    # Approval metadata
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_requests',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    decision_note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.employee} | {self.start_date} -> {self.end_date} ({self.get_status_display()})'

    @property
    def duration_days(self):
        """Inclusive number of calendar days covered by the request."""
        return (self.end_date - self.start_date).days + 1

    def overlapping_requests(self):
        """Return other non-rejected requests for the same employee that overlap.

        Two date ranges [a_start, a_end] and [b_start, b_end] overlap when
        a_start <= b_end AND b_start <= a_end.
        """
        if not (self.employee_id and self.start_date and self.end_date):
            return LeaveRequest.objects.none()

        qs = LeaveRequest.objects.filter(
            employee_id=self.employee_id,
            start_date__lte=self.end_date,
            end_date__gte=self.start_date,
        ).exclude(status=self.Status.REJECTED)

        if self.pk:
            qs = qs.exclude(pk=self.pk)
        return qs

    def clean(self):
        errors = {}

        if self.start_date and self.end_date and self.end_date < self.start_date:
            errors['end_date'] = 'End date cannot be before the start date.'

        # No overlapping leave dates for the same employee.
        if not errors and self.overlapping_requests().exists():
            errors['start_date'] = (
                'These dates overlap with an existing leave request.'
            )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
