from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from leave.models import LeaveRequest

User = get_user_model()


class Command(BaseCommand):
    help = 'Create demo manager/employee accounts and sample leave requests.'

    def handle(self, *args, **options):
        manager, _ = User.objects.get_or_create(
            username='manager',
            defaults={'is_staff': True, 'is_superuser': True},
        )
        manager.is_staff = True
        manager.set_password('manager123')
        manager.save()

        employee, _ = User.objects.get_or_create(username='employee')
        employee.set_password('employee123')
        employee.save()

        if not employee.leave_requests.exists():
            samples = [
                (LeaveRequest.LeaveType.ANNUAL, date(2026, 7, 6),
                 date(2026, 7, 10), 'Summer holiday', LeaveRequest.Status.PENDING),
                (LeaveRequest.LeaveType.SICK, date(2026, 6, 1),
                 date(2026, 6, 2), 'Flu', LeaveRequest.Status.APPROVED),
            ]
            for leave_type, start, end, reason, status in samples:
                LeaveRequest.objects.create(
                    employee=employee,
                    leave_type=leave_type,
                    start_date=start,
                    end_date=end,
                    reason=reason,
                    status=status,
                )

        self.stdout.write(self.style.SUCCESS(
            'Demo data ready.\n'
            '  Manager : manager / manager123\n'
            '  Employee: employee / employee123'
        ))
