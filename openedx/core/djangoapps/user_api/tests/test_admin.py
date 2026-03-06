"""
Tests for user_api Django admin actions.
"""
from django.contrib.admin.sites import AdminSite
from django.test import RequestFactory, TestCase

from common.djangoapps.student.tests.factories import UserFactory
from openedx.core.djangoapps.user_api.admin import UserRetirementPartnerReportingStatusAdmin
from openedx.core.djangoapps.user_api.models import UserRetirementPartnerReportingStatus


class MockMessages:
    """Minimal stand-in for django.contrib.messages middleware."""

    def __init__(self):
        self.messages = []

    def add(self, level, message, extra_tags):
        self.messages.append(message)


class UserRetirementPartnerReportingStatusAdminTest(TestCase):
    """
    Tests for the UserRetirementPartnerReportingStatusAdmin bulk actions.
    """

    def setUp(self):
        super().setUp()
        self.site = AdminSite()
        self.admin = UserRetirementPartnerReportingStatusAdmin(
            UserRetirementPartnerReportingStatus, self.site
        )
        self.factory = RequestFactory()
        self.superuser = UserFactory(is_staff=True, is_superuser=True)

        # Create two records, one already True and one already False.
        user_a = UserFactory()
        user_b = UserFactory()
        self.record_true = UserRetirementPartnerReportingStatus.objects.create(
            user=user_a,
            original_username=user_a.username,
            original_email=user_a.email,
            original_name="User A",
            is_being_processed=True,
        )
        self.record_false = UserRetirementPartnerReportingStatus.objects.create(
            user=user_b,
            original_username=user_b.username,
            original_email=user_b.email,
            original_name="User B",
            is_being_processed=False,
        )

    def _make_request(self):
        request = self.factory.post("/")
        request.user = self.superuser
        request._messages = MockMessages()
        return request

    def test_reset_state_false_sets_is_being_processed_to_false(self):
        """
        reset_state_false should bulk-update is_being_processed to False for all
        records in the queryset, including those already set to True.
        """
        request = self._make_request()
        queryset = UserRetirementPartnerReportingStatus.objects.filter(
            pk=self.record_true.pk
        )
        self.admin.reset_state_false(request, queryset)
        self.record_true.refresh_from_db()
        self.assertFalse(self.record_true.is_being_processed)

    def test_reset_state_false_message_single_user(self):
        """
        reset_state_false should emit the correct singular message when one record is updated.
        """
        request = self._make_request()
        queryset = UserRetirementPartnerReportingStatus.objects.filter(
            pk=self.record_true.pk
        )
        self.admin.reset_state_false(request, queryset)
        self.assertIn("one user was", request._messages.messages[0])
        self.assertIn("False", request._messages.messages[0])

    def test_reset_state_false_message_multiple_users(self):
        """
        reset_state_false should emit the correct plural message when multiple records are updated.
        """
        request = self._make_request()
        queryset = UserRetirementPartnerReportingStatus.objects.all()
        self.admin.reset_state_false(request, queryset)
        self.assertIn("2 users were", request._messages.messages[0])
        self.assertIn("False", request._messages.messages[0])

    def test_reset_state_true_sets_is_being_processed_to_true(self):
        """
        reset_state_true should bulk-update is_being_processed to True for all
        records in the queryset, including those already set to False.
        """
        request = self._make_request()
        queryset = UserRetirementPartnerReportingStatus.objects.filter(
            pk=self.record_false.pk
        )
        self.admin.reset_state_true(request, queryset)
        self.record_false.refresh_from_db()
        self.assertTrue(self.record_false.is_being_processed)

    def test_reset_state_true_message_single_user(self):
        """
        reset_state_true should emit the correct singular message when one record is updated.
        """
        request = self._make_request()
        queryset = UserRetirementPartnerReportingStatus.objects.filter(
            pk=self.record_false.pk
        )
        self.admin.reset_state_true(request, queryset)
        self.assertIn("one user was", request._messages.messages[0])
        self.assertIn("True", request._messages.messages[0])

    def test_reset_state_true_message_multiple_users(self):
        """
        reset_state_true should emit the correct plural message when multiple records are updated.
        """
        request = self._make_request()
        queryset = UserRetirementPartnerReportingStatus.objects.all()
        self.admin.reset_state_true(request, queryset)
        self.assertIn("2 users were", request._messages.messages[0])
        self.assertIn("True", request._messages.messages[0])

    def test_actions_list_contains_both_reset_actions(self):
        """
        The admin class should expose both reset_state_false and reset_state_true
        as registered actions so both bulk operations are available in the UI.
        """
        self.assertIn("reset_state_false", self.admin.actions)
        self.assertIn("reset_state_true", self.admin.actions)

    def test_reset_state_false_short_description(self):
        """reset_state_false should carry the correct human-readable label."""
        self.assertEqual(
            self.admin.reset_state_false.short_description,
            "Reset is_being_processed to False",
        )

    def test_reset_state_true_short_description(self):
        """reset_state_true should carry the correct human-readable label."""
        self.assertEqual(
            self.admin.reset_state_true.short_description,
            "Reset is_being_processed to True",
        )
