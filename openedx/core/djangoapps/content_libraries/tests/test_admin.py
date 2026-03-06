"""
Unit tests for the Content Libraries admin module.
"""
from django.contrib import admin
from django.test import TestCase

from openedx.core.djangoapps.content_libraries.admin import ContentLibraryAdmin
from openedx.core.djangoapps.content_libraries.models import ContentLibrary


class ContentLibraryAdminTest(TestCase):
    """
    Tests for ContentLibraryAdmin registration and configuration.
    """

    def test_content_library_admin_is_registered(self):
        """
        ContentLibrary should be registered with the admin site.
        """
        self.assertIn(ContentLibrary, admin.site._registry)

    def test_content_library_admin_class(self):
        """
        The registered ModelAdmin for ContentLibrary should be ContentLibraryAdmin.
        """
        registered_admin = admin.site._registry.get(ContentLibrary)
        self.assertIsInstance(registered_admin, ContentLibraryAdmin)

    def test_content_library_admin_has_no_permission_inline(self):
        """
        ContentLibraryAdmin should not include ContentLibraryPermissionInline
        in its inlines.

        After deprecation of ContentLibraryPermission model and removal of the
        inline, the inlines attribute should be empty.
        """
        registered_admin = admin.site._registry.get(ContentLibrary)
        self.assertEqual(
            list(registered_admin.inlines),
            [],
            "ContentLibraryAdmin should not have any inlines after removing "
            "ContentLibraryPermissionInline.",
        )

    def test_content_library_permission_inline_not_importable(self):
        """
        ContentLibraryPermissionInline should no longer exist in the admin module.
        """
        from openedx.core.djangoapps.content_libraries import admin as libraries_admin
        self.assertFalse(
            hasattr(libraries_admin, 'ContentLibraryPermissionInline'),
            "ContentLibraryPermissionInline should have been removed from the admin module.",
        )
