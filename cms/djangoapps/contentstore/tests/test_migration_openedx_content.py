"""
Tests verifying that Django model ForeignKey fields reference openedx_content app
after the migration that consolidated openedx-learning authoring apps.

These tests confirm the expected FK targets so that accidental regressions
(e.g., reverting to the old oel_* app labels) would be caught.
"""
from django.test import SimpleTestCase

from cms.djangoapps.contentstore.models import ComponentLink, ContainerLink
from cms.djangoapps.modulestore_migrator.models import (
    ModulestoreBlockMigration,
    ModulestoreMigration,
)
from openedx.core.djangoapps.content_libraries.models import ContentLibrary


class TestComponentLinkFKTargetsOpenedxContent(SimpleTestCase):
    """
    Verify that ComponentLink FK fields point to openedx_content app models.
    """

    def test_upstream_block_fk_app_label(self):
        """
        ComponentLink.upstream_block must reference openedx_content.Component,
        not the old oel_components app.
        """
        field = ComponentLink._meta.get_field('upstream_block')
        related_model = field.related_model
        self.assertEqual(
            related_model._meta.app_label,
            'openedx_content',
            "ComponentLink.upstream_block should FK to openedx_content app, "
            f"but got app_label={related_model._meta.app_label\!r}",
        )
        self.assertEqual(
            related_model.__name__,
            'Component',
        )


class TestContainerLinkFKTargetsOpenedxContent(SimpleTestCase):
    """
    Verify that ContainerLink FK fields point to openedx_content app models.
    """

    def test_upstream_container_fk_app_label(self):
        """
        ContainerLink.upstream_container must reference openedx_content.Container,
        not the old oel_components app.
        """
        field = ContainerLink._meta.get_field('upstream_container')
        related_model = field.related_model
        self.assertEqual(
            related_model._meta.app_label,
            'openedx_content',
            "ContainerLink.upstream_container should FK to openedx_content app, "
            f"but got app_label={related_model._meta.app_label\!r}",
        )
        self.assertEqual(
            related_model.__name__,
            'Container',
        )


class TestContentLibraryFKTargetsOpenedxContent(SimpleTestCase):
    """
    Verify that ContentLibrary FK fields point to openedx_content app models.
    """

    def test_learning_package_fk_app_label(self):
        """
        ContentLibrary.learning_package must reference openedx_content.LearningPackage.
        """
        field = ContentLibrary._meta.get_field('learning_package')
        related_model = field.related_model
        self.assertEqual(
            related_model._meta.app_label,
            'openedx_content',
            "ContentLibrary.learning_package should FK to openedx_content app, "
            f"but got app_label={related_model._meta.app_label\!r}",
        )
        self.assertEqual(
            related_model.__name__,
            'LearningPackage',
        )


class TestModulestoreMigrationFKTargetsOpenedxContent(SimpleTestCase):
    """
    Verify that ModulestoreMigration FK fields point to openedx_content app models.
    """

    def test_target_fk_app_label(self):
        """
        ModulestoreMigration.target must reference openedx_content.LearningPackage.
        """
        field = ModulestoreMigration._meta.get_field('target')
        related_model = field.related_model
        self.assertEqual(
            related_model._meta.app_label,
            'openedx_content',
            "ModulestoreMigration.target should FK to openedx_content app, "
            f"but got app_label={related_model._meta.app_label\!r}",
        )
        self.assertEqual(
            related_model.__name__,
            'LearningPackage',
        )

    def test_change_log_fk_app_label(self):
        """
        ModulestoreMigration.change_log must reference openedx_content.DraftChangeLog.
        """
        field = ModulestoreMigration._meta.get_field('change_log')
        related_model = field.related_model
        self.assertEqual(
            related_model._meta.app_label,
            'openedx_content',
            "ModulestoreMigration.change_log should FK to openedx_content app, "
            f"but got app_label={related_model._meta.app_label\!r}",
        )
        self.assertEqual(
            related_model.__name__,
            'DraftChangeLog',
        )

    def test_target_collection_fk_app_label(self):
        """
        ModulestoreMigration.target_collection must reference openedx_content.Collection.
        """
        field = ModulestoreMigration._meta.get_field('target_collection')
        related_model = field.related_model
        self.assertEqual(
            related_model._meta.app_label,
            'openedx_content',
            "ModulestoreMigration.target_collection should FK to openedx_content app, "
            f"but got app_label={related_model._meta.app_label\!r}",
        )
        self.assertEqual(
            related_model.__name__,
            'Collection',
        )


class TestModulestoreBlockMigrationFKTargetsOpenedxContent(SimpleTestCase):
    """
    Verify that ModulestoreBlockMigration FK fields point to openedx_content app models.
    """

    def test_target_fk_app_label(self):
        """
        ModulestoreBlockMigration.target must reference openedx_content.PublishableEntity.
        """
        field = ModulestoreBlockMigration._meta.get_field('target')
        related_model = field.related_model
        self.assertEqual(
            related_model._meta.app_label,
            'openedx_content',
            "ModulestoreBlockMigration.target should FK to openedx_content app, "
            f"but got app_label={related_model._meta.app_label\!r}",
        )
        self.assertEqual(
            related_model.__name__,
            'PublishableEntity',
        )

    def test_change_log_record_fk_app_label(self):
        """
        ModulestoreBlockMigration.change_log_record must reference openedx_content.DraftChangeLogRecord.
        """
        field = ModulestoreBlockMigration._meta.get_field('change_log_record')
        related_model = field.related_model
        self.assertEqual(
            related_model._meta.app_label,
            'openedx_content',
            "ModulestoreBlockMigration.change_log_record should FK to openedx_content app, "
            f"but got app_label={related_model._meta.app_label\!r}",
        )
        self.assertEqual(
            related_model.__name__,
            'DraftChangeLogRecord',
        )
