"""
Tests for DiscussionConfigService and the has_permission helper moved to models.py.
"""

from unittest import mock
from unittest.mock import MagicMock, patch

from django.test import TestCase, override_settings
from opaque_keys.edx.keys import CourseKey

from openedx.core.djangoapps.discussions.models import DiscussionsConfiguration, Provider
from openedx.core.djangoapps.discussions.services import DiscussionConfigService
from openedx.core.djangoapps.django_comment_common.models import has_permission


class HasPermissionTest(TestCase):
    """
    Tests for the has_permission function moved from permissions.py into models.py.
    """

    def _make_user(self, user_id=42):
        user = MagicMock()
        user.id = user_id
        user.is_authenticated = True
        return user

    def _make_course_key(self):
        return CourseKey.from_string("course-v1:edX+Test+2024")

    def test_returns_true_when_permission_present(self):
        """
        has_permission returns True when the permission is in the resolved set.
        """
        user = self._make_user()
        course_id = self._make_course_key()
        with patch(
            "openedx.core.djangoapps.django_comment_common.models.all_permissions_for_user_in_course",
            return_value={"create_thread", "create_comment"},
        ):
            result = has_permission(user, "create_thread", course_id)
        assert result is True

    def test_returns_false_when_permission_absent(self):
        """
        has_permission returns False when the permission is NOT in the resolved set.
        """
        user = self._make_user()
        course_id = self._make_course_key()
        with patch(
            "openedx.core.djangoapps.django_comment_common.models.all_permissions_for_user_in_course",
            return_value={"create_comment"},
        ):
            result = has_permission(user, "moderate", course_id)
        assert result is False

    def test_caches_permissions_for_same_user_and_course(self):
        """
        has_permission only calls all_permissions_for_user_in_course once per
        user+course combination within the same request.
        """
        user = self._make_user(user_id=99)
        course_id = self._make_course_key()
        with patch(
            "openedx.core.djangoapps.django_comment_common.models.all_permissions_for_user_in_course",
            return_value={"create_thread"},
        ) as mock_all_perms:
            has_permission(user, "create_thread", course_id)
            has_permission(user, "create_comment", course_id)
        # Should have been called only once (second call hits request cache)
        assert mock_all_perms.call_count == 1

    def test_accepts_none_course_id(self):
        """
        has_permission accepts None as course_id (global permissions).
        """
        user = self._make_user()
        with patch(
            "openedx.core.djangoapps.django_comment_common.models.all_permissions_for_user_in_course",
            return_value={"create_thread"},
        ):
            result = has_permission(user, "create_thread", course_id=None)
        assert result is True

    def test_raises_assertion_error_for_invalid_course_id_type(self):
        """
        has_permission raises AssertionError when course_id is not a CourseKey or None.
        """
        user = self._make_user()
        with self.assertRaises(AssertionError):
            has_permission(user, "create_thread", course_id="not-a-course-key")


class DiscussionConfigServiceHasPermissionTest(TestCase):
    """
    Tests for DiscussionConfigService.has_permission delegate.
    """

    def setUp(self):
        super().setUp()
        self.service = DiscussionConfigService()
        self.user = MagicMock()
        self.user.id = 7
        self.course_key = CourseKey.from_string("course-v1:edX+Disc+2024")

    def test_delegates_to_has_permission(self):
        """
        DiscussionConfigService.has_permission delegates to models.has_permission.
        """
        with patch(
            "openedx.core.djangoapps.discussions.services.has_permission",
            return_value=True,
        ) as mock_hp:
            result = self.service.has_permission(self.user, "create_thread", self.course_key)
        mock_hp.assert_called_once_with(self.user, "create_thread", self.course_key)
        assert result is True

    def test_delegates_false_result(self):
        """
        DiscussionConfigService.has_permission propagates False from models.has_permission.
        """
        with patch(
            "openedx.core.djangoapps.discussions.services.has_permission",
            return_value=False,
        ):
            result = self.service.has_permission(self.user, "moderate", self.course_key)
        assert result is False


class DiscussionConfigServiceIsDiscussionVisibleTest(TestCase):
    """
    Tests for DiscussionConfigService.is_discussion_visible.
    """

    def setUp(self):
        super().setUp()
        self.service = DiscussionConfigService()
        self.course_key = CourseKey.from_string("course-v1:edX+Disc+2024")

    def test_returns_true_for_legacy_provider(self):
        """
        is_discussion_visible returns True when the course uses the LEGACY provider.
        """
        mock_config = MagicMock()
        mock_config.provider_type = Provider.LEGACY
        with patch.object(DiscussionsConfiguration, "get", return_value=mock_config):
            result = self.service.is_discussion_visible(self.course_key)
        assert result is True

    def test_returns_false_for_non_legacy_provider(self):
        """
        is_discussion_visible returns False when the course uses a non-LEGACY provider.
        """
        mock_config = MagicMock()
        mock_config.provider_type = Provider.OPEN_EDX
        with patch.object(DiscussionsConfiguration, "get", return_value=mock_config):
            result = self.service.is_discussion_visible(self.course_key)
        assert result is False


class DiscussionConfigServiceIsDiscussionEnabledTest(TestCase):
    """
    Tests for DiscussionConfigService.is_discussion_enabled.
    """

    def setUp(self):
        super().setUp()
        self.service = DiscussionConfigService()

    @override_settings(ENABLE_DISCUSSION_SERVICE=True)
    def test_returns_true_when_setting_enabled(self):
        """
        is_discussion_enabled returns True when ENABLE_DISCUSSION_SERVICE is True.
        """
        assert self.service.is_discussion_enabled() is True

    @override_settings(ENABLE_DISCUSSION_SERVICE=False)
    def test_returns_false_when_setting_disabled(self):
        """
        is_discussion_enabled returns False when ENABLE_DISCUSSION_SERVICE is False.
        """
        assert self.service.is_discussion_enabled() is False
