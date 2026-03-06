"""
Tests verifying the removal of the Announcements Django app.

These tests confirm that the openedx.features.announcements app no longer
provides importable models, views, or URL configurations, and that the
cms.djangoapps.maintenance app is also removed from the project.
"""

import importlib

from django.apps import apps
from django.test import TestCase


class TestAnnouncementsAppRemoval(TestCase):
    """
    Verify that the announcements Django app has been fully removed.
    """

    def test_announcements_not_in_installed_apps(self):
        """
        The announcements app should not be registered in INSTALLED_APPS.
        """
        app_labels = [app_config.label for app_config in apps.get_app_configs()]
        self.assertNotIn('announcements', app_labels)

    def test_announcements_model_not_importable(self):
        """
        Importing the Announcement model should raise ModuleNotFoundError
        after the app is removed.
        """
        with self.assertRaises((ImportError, ModuleNotFoundError)):
            importlib.import_module('openedx.features.announcements.models')

    def test_announcements_views_not_importable(self):
        """
        Importing the announcements views should raise ModuleNotFoundError
        after the app is removed.
        """
        with self.assertRaises((ImportError, ModuleNotFoundError)):
            importlib.import_module('openedx.features.announcements.views')

    def test_announcements_forms_not_importable(self):
        """
        Importing the AnnouncementForm should raise ModuleNotFoundError
        after the app is removed.
        """
        with self.assertRaises((ImportError, ModuleNotFoundError)):
            importlib.import_module('openedx.features.announcements.forms')


class TestMaintenanceAppRemoval(TestCase):
    """
    Verify that the cms.djangoapps.maintenance app has been fully removed.
    """

    def test_maintenance_not_in_installed_apps(self):
        """
        The maintenance app should not be registered in INSTALLED_APPS.
        """
        app_labels = [app_config.label for app_config in apps.get_app_configs()]
        self.assertNotIn('maintenance', app_labels)

    def test_maintenance_views_not_importable(self):
        """
        Importing the maintenance views should raise ModuleNotFoundError
        after the app is removed.
        """
        with self.assertRaises((ImportError, ModuleNotFoundError)):
            importlib.import_module('cms.djangoapps.maintenance.views')
