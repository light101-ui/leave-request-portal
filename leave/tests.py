from datetime import date

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import LeaveRequest

User = get_user_model()


def make_request(employee, start, end, **kwargs):
    return LeaveRequest(
        employee=employee,
        start_date=date(2026, 7, start),
        end_date=date(2026, 7, end),
        **kwargs,
    )


class OverlapValidationTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user('alice', password='pw')
        self.bob = User.objects.create_user('bob', password='pw')

    def test_non_overlapping_is_allowed(self):
        make_request(self.alice, 1, 5).save()
        # Adjacent, non-overlapping range should save fine.
        make_request(self.alice, 6, 10).save()
        self.assertEqual(self.alice.leave_requests.count(), 2)

    def test_exact_overlap_is_rejected(self):
        make_request(self.alice, 1, 5).save()
        with self.assertRaises(ValidationError):
            make_request(self.alice, 1, 5).save()

    def test_partial_overlap_is_rejected(self):
        make_request(self.alice, 1, 5).save()
        with self.assertRaises(ValidationError):
            make_request(self.alice, 4, 8).save()

    def test_contained_overlap_is_rejected(self):
        make_request(self.alice, 1, 10).save()
        with self.assertRaises(ValidationError):
            make_request(self.alice, 3, 6).save()

    def test_other_employee_can_overlap(self):
        make_request(self.alice, 1, 5).save()
        # Same dates, different employee — allowed.
        make_request(self.bob, 1, 5).save()
        self.assertEqual(LeaveRequest.objects.count(), 2)

    def test_end_before_start_is_rejected(self):
        with self.assertRaises(ValidationError):
            make_request(self.alice, 10, 5).save()

    def test_rejected_request_does_not_block_new_dates(self):
        first = make_request(self.alice, 1, 5)
        first.save()
        first.status = LeaveRequest.Status.REJECTED
        first.save(update_fields=['status'])
        # Same dates can be re-requested once the prior one is rejected.
        make_request(self.alice, 1, 5).save()
        self.assertEqual(
            self.alice.leave_requests.filter(
                status=LeaveRequest.Status.PENDING).count(),
            1,
        )


class ApprovalFlowTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user(
            'manager', password='pw', is_staff=True)
        self.employee = User.objects.create_user('emp', password='pw')
        self.leave = make_request(self.employee, 1, 5)
        self.leave.save()

    def test_queue_lists_pending_requests(self):
        self.client.login(username='manager', password='pw')
        resp = self.client.get(reverse('approval_queue'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'emp')

    def test_non_manager_cannot_access_queue(self):
        self.client.login(username='emp', password='pw')
        resp = self.client.get(reverse('approval_queue'))
        # user_passes_test redirects to login when the check fails.
        self.assertEqual(resp.status_code, 302)

    def test_manager_can_approve(self):
        self.client.login(username='manager', password='pw')
        resp = self.client.post(
            reverse('review_request', args=[self.leave.pk]),
            {'decision': 'APPROVED', 'decision_note': 'Enjoy!'},
        )
        self.assertRedirects(resp, reverse('approval_queue'))
        self.leave.refresh_from_db()
        self.assertEqual(self.leave.status, LeaveRequest.Status.APPROVED)
        self.assertEqual(self.leave.reviewed_by, self.manager)
        self.assertEqual(self.leave.decision_note, 'Enjoy!')
        self.assertIsNotNone(self.leave.reviewed_at)

    def test_manager_can_reject(self):
        self.client.login(username='manager', password='pw')
        self.client.post(
            reverse('review_request', args=[self.leave.pk]),
            {'decision': 'REJECTED', 'decision_note': 'Too busy'},
        )
        self.leave.refresh_from_db()
        self.assertEqual(self.leave.status, LeaveRequest.Status.REJECTED)

    def test_already_reviewed_request_is_not_re_decided(self):
        self.leave.status = LeaveRequest.Status.APPROVED
        self.leave.reviewed_by = self.manager
        self.leave.reviewed_at = timezone.now()
        self.leave.save(update_fields=['status', 'reviewed_by', 'reviewed_at'])

        self.client.login(username='manager', password='pw')
        self.client.post(
            reverse('review_request', args=[self.leave.pk]),
            {'decision': 'REJECTED'},
        )
        self.leave.refresh_from_db()
        # Stays approved — a settled request can't be flipped from the queue.
        self.assertEqual(self.leave.status, LeaveRequest.Status.APPROVED)


class ApplyViewTests(TestCase):
    def setUp(self):
        self.employee = User.objects.create_user('emp', password='pw')

    def test_apply_creates_pending_request(self):
        self.client.login(username='emp', password='pw')
        resp = self.client.post(reverse('apply_leave'), {
            'leave_type': 'ANNUAL',
            'start_date': '2026-08-01',
            'end_date': '2026-08-05',
            'reason': 'Holiday',
        })
        self.assertRedirects(resp, reverse('leave_history'))
        leave = self.employee.leave_requests.get()
        self.assertEqual(leave.status, LeaveRequest.Status.PENDING)

    def test_apply_rejects_overlap_with_form_error(self):
        make_request(self.employee, 1, 5).save()
        self.client.login(username='emp', password='pw')
        resp = self.client.post(reverse('apply_leave'), {
            'leave_type': 'ANNUAL',
            'start_date': '2026-07-03',
            'end_date': '2026-07-08',
            'reason': '',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'overlap')
        self.assertEqual(self.employee.leave_requests.count(), 1)
