"""
Tests for user_api Django admin configuration.
"""
from unittest import mock

from django.contrib.admin.sites import AdminSite
from django.test import TestCase

from common.djangoapps.student.tests.factories import UserFactory

from openedx.core.djangoapps.user_api.admin import UserRetirementPartnerReportingStatusAdmin
from openedx.core.djangoapps.user_api.models import UserRetirementPartnerReportingStatus


def _make_partner_status(user, is_being_processed=False):
    """Helper to create a UserRetirementPartnerReportingStatus record."""
    return UserRetirementPartnerReportingStatus.objects.create(
        user=user,
        original_username=user.username,
        original_email=user.email,
        original_name='',
        is_being_processed=is_being_processed,
    )


class UserRetirementPartnerReportingStatusAdminActionsTest(TestCase):
    """
    Tests for the admin actions on UserRetirementPartnerReportingStatusAdmin.
    """

    def setUp(self):
        super().setUp()
        self.site = AdminSite()
        self.admin = UserRetirementPartnerReportingStatusAdmin(
            UserRetirementPartnerReportingStatus, self.site
        )
        self.user1 = UserFactory.create()
        self.user2 = UserFactory.create()

    def test_actions_list_contains_reset_state_false_and_reset_state_true(self):
        """The admin actions list must expose both reset_state_false and reset_state_true."""
        assert 'reset_state_false' in self.admin.actions
        assert 'reset_state_true' in self.admin.actions

    def test_actions_list_does_not_contain_old_reset_state(self):
        """The old single reset_state action must no longer be present."""
        assert 'reset_state' not in self.admin.actions

    def test_reset_state_false_sets_is_being_processed_to_false(self):
        """reset_state_false must bulk-update is_being_processed to False."""
        status1 = _make_partner_status(self.user1, is_being_processed=True)
        status2 = _make_partner_status(self.user2, is_being_processed=True)

        request = mock.Mock()
        queryset = UserRetirementPartnerReportingStatus.objects.filter(
            pk__in=[status1.pk, status2.pk]
        )
        self.admin.reset_state_false(request, queryset)

        status1.refresh_from_db()
        status2.refresh_from_db()
        assert status1.is_being_processed is False
        assert status2.is_being_processed is False

    def test_reset_state_true_sets_is_being_processed_to_true(self):
        """reset_state_true must bulk-update is_being_processed to True."""
        status1 = _make_partner_status(self.user1, is_being_processed=False)
        status2 = _make_partner_status(self.user2, is_being_processed=False)

        request = mock.Mock()
        queryset = UserRetirementPartnerReportingStatus.objects.filter(
            pk__in=[status1.pk, status2.pk]
        )
        self.admin.reset_state_true(request, queryset)

        status1.refresh_from_db()
        status2.refresh_from_db()
        assert status1.is_being_processed is True
        assert status2.is_being_processed is True

    def test_reset_state_false_single_row_message(self):
        """reset_state_false sends the singular success message for one row."""
        status1 = _make_partner_status(self.user1, is_being_processed=True)

        request = mock.Mock()
        queryset = UserRetirementPartnerReportingStatus.objects.filter(pk=status1.pk)
        self.admin.message_user = mock.Mock()
        self.admin.reset_state_false(request, queryset)
        self.admin.message_user.assert_called_once_with(
            request, "one user was successfully reset to False."
        )

    def test_reset_state_true_single_row_message(self):
        """reset_state_true sends the singular success message for one row."""
        status1 = _make_partner_status(self.user1, is_being_processed=False)

        request = mock.Mock()
        queryset = UserRetirementPartnerReportingStatus.objects.filter(pk=status1.pk)
        self.admin.message_user = mock.Mock()
        self.admin.reset_state_true(request, queryset)
        self.admin.message_user.assert_called_once_with(
            request, "one user was successfully reset to True."
        )

    def test_reset_state_false_plural_message(self):
        """reset_state_false sends the plural success message for multiple rows."""
        status1 = _make_partner_status(self.user1, is_being_processed=True)
        status2 = _make_partner_status(self.user2, is_being_processed=True)

        request = mock.Mock()
        queryset = UserRetirementPartnerReportingStatus.objects.filter(
            pk__in=[status1.pk, status2.pk]
        )
        self.admin.message_user = mock.Mock()
        self.admin.reset_state_false(request, queryset)
        self.admin.message_user.assert_called_once_with(
            request, "2 users were successfully reset to False."
        )

    def test_reset_state_true_plural_message(self):
        """reset_state_true sends the plural success message for multiple rows."""
        status1 = _make_partner_status(self.user1, is_being_processed=False)
        status2 = _make_partner_status(self.user2, is_being_processed=False)

        request = mock.Mock()
        queryset = UserRetirementPartnerReportingStatus.objects.filter(
            pk__in=[status1.pk, status2.pk]
        )
        self.admin.message_user = mock.Mock()
        self.admin.reset_state_true(request, queryset)
        self.admin.message_user.assert_called_once_with(
            request, "2 users were successfully reset to True."
        )
