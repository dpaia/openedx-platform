"""
Test the notification app models after removal of CourseNotificationPreference.
"""
import pytest
from django.test import TestCase

from common.djangoapps.student.tests.factories import UserFactory
from openedx.core.djangoapps.notifications.base_notification import COURSE_NOTIFICATION_TYPES
from openedx.core.djangoapps.notifications.models import NotificationPreference, create_notification_preference


class TestCourseNotificationPreferenceRemoved(TestCase):
    """
    Tests that CourseNotificationPreference has been removed from models.
    """

    def test_course_notification_preference_not_in_models(self):
        """
        Verify that CourseNotificationPreference is no longer exported from the models module.
        """
        import openedx.core.djangoapps.notifications.models as notifications_models
        self.assertFalse(
            hasattr(notifications_models, 'CourseNotificationPreference'),
            "CourseNotificationPreference should have been removed from models"
        )

    def test_course_notification_config_version_not_in_models(self):
        """
        Verify that COURSE_NOTIFICATION_CONFIG_VERSION is no longer exported from the models module.
        """
        import openedx.core.djangoapps.notifications.models as notifications_models
        self.assertFalse(
            hasattr(notifications_models, 'COURSE_NOTIFICATION_CONFIG_VERSION'),
            "COURSE_NOTIFICATION_CONFIG_VERSION should have been removed from models"
        )


@pytest.mark.django_db
class TestNotificationPreferenceModel(TestCase):
    """
    Tests for the NotificationPreference model, which replaces CourseNotificationPreference.
    """

    def test_create_notification_preference(self):
        """
        Verify that create_notification_preference returns a valid NotificationPreference instance
        for a known notification type.
        """
        user = UserFactory()
        notification_type = next(iter(COURSE_NOTIFICATION_TYPES))
        pref = create_notification_preference(user.id, notification_type)
        self.assertIsInstance(pref, NotificationPreference)
        self.assertEqual(pref.user_id, user.id)
        self.assertEqual(pref.type, notification_type)

    def test_notification_preference_unique_together(self):
        """
        Verify that NotificationPreference enforces unique_together on (user, app, type).
        """
        from django.db import IntegrityError
        user = UserFactory()
        notification_type = next(iter(COURSE_NOTIFICATION_TYPES))
        pref = create_notification_preference(user.id, notification_type)
        pref.save()

        duplicate = create_notification_preference(user.id, notification_type)
        with self.assertRaises(IntegrityError):
            duplicate.save()

    def test_create_default_preferences_for_user(self):
        """
        Verify that create_default_preferences_for_user creates one preference per notification type.
        """
        user = UserFactory()
        preferences = NotificationPreference.create_default_preferences_for_user(user.id)
        preference_types = {pref.type for pref in preferences}
        expected_types = set(COURSE_NOTIFICATION_TYPES.keys())
        self.assertEqual(preference_types, expected_types)

    def test_create_default_preferences_idempotent(self):
        """
        Verify that calling create_default_preferences_for_user twice does not create duplicates.
        """
        user = UserFactory()
        NotificationPreference.create_default_preferences_for_user(user.id)
        NotificationPreference.create_default_preferences_for_user(user.id)
        count = NotificationPreference.objects.filter(user_id=user.id).count()
        self.assertEqual(count, len(COURSE_NOTIFICATION_TYPES))

    def test_is_enabled_for_any_channel(self):
        """
        Verify is_enabled_for_any_channel returns True when at least one channel is enabled.
        """
        user = UserFactory()
        notification_type = next(iter(COURSE_NOTIFICATION_TYPES))
        pref = create_notification_preference(user.id, notification_type)
        pref.web = True
        pref.push = False
        pref.email = False
        self.assertTrue(pref.is_enabled_for_any_channel())

    def test_is_not_enabled_for_any_channel(self):
        """
        Verify is_enabled_for_any_channel returns False when all channels are disabled.
        """
        user = UserFactory()
        notification_type = next(iter(COURSE_NOTIFICATION_TYPES))
        pref = create_notification_preference(user.id, notification_type)
        pref.web = False
        pref.push = False
        pref.email = False
        self.assertFalse(pref.is_enabled_for_any_channel())

    def test_get_channels_for_notification_type(self):
        """
        Verify get_channels_for_notification_type returns the correct enabled channels.
        """
        user = UserFactory()
        notification_type = next(iter(COURSE_NOTIFICATION_TYPES))
        pref = create_notification_preference(user.id, notification_type)
        pref.web = True
        pref.push = True
        pref.email = False
        channels = pref.get_channels_for_notification_type()
        self.assertIn('web', channels)
        self.assertIn('push', channels)
        self.assertNotIn('email', channels)


@pytest.mark.django_db
class TestCreateUserAccountPreferencesSignal(TestCase):
    """
    Tests for the create_user_account_preferences signal handler that creates
    NotificationPreference records when a new user is created.
    """

    def test_user_creation_creates_notification_preferences(self):
        """
        Verify that creating a new user triggers creation of NotificationPreference records
        for all known notification types.
        """
        user = UserFactory()
        preferences = NotificationPreference.objects.filter(user_id=user.id)
        preference_types = set(preferences.values_list('type', flat=True))
        expected_types = set(COURSE_NOTIFICATION_TYPES.keys())
        self.assertEqual(preference_types, expected_types)
