"""
Tests verifying that the downstream_customized JSONField on ComponentLink and
ContainerLink replaces the old boolean downstream_is_modified field.

These tests exercise:
- Default value of downstream_customized is an empty list.
- update_or_create stores and round-trips a list of field names.
- Updating an existing link with a new downstream_customized value is persisted.
- Both ComponentLink and ContainerLink share this behaviour via EntityLinkBase.
"""
from uuid import uuid4

from django.test import TestCase
from opaque_keys.edx.locator import BlockUsageLocator, CourseLocator, LibraryUsageLocatorV2, LibraryContainerLocator

from openedx.core.djangolib.testing.utils import skip_unless_cms

from ..models import ComponentLink, ContainerLink


def _component_usage_key():
    """Generate a unique course block usage key for testing."""
    course_key = CourseLocator(org='TestOrg', course='TestCourse', run=str(uuid4())[:8])
    return BlockUsageLocator(course_key=course_key, block_type='html', block_id=str(uuid4())[:8])


def _container_usage_key():
    """Generate a unique vertical usage key for testing."""
    course_key = CourseLocator(org='TestOrg', course='TestCourse', run=str(uuid4())[:8])
    return BlockUsageLocator(course_key=course_key, block_type='vertical', block_id=str(uuid4())[:8])


def _library_usage_key():
    """Generate a unique library component usage key."""
    return LibraryUsageLocatorV2.from_string(f"lb:TestOrg:TestLib:html:{uuid4()}")


def _library_container_key():
    """Generate a unique library container key."""
    return LibraryContainerLocator.from_string(f"lct:TestOrg:TestLib:unit:{uuid4()}")


@skip_unless_cms
class ComponentLinkDownstreamCustomizedTest(TestCase):
    """
    Tests for the downstream_customized field on ComponentLink.
    """

    def _create_component_link(self, downstream_customized=None):
        upstream_key = _library_usage_key()
        downstream_key = _component_usage_key()
        course_key = downstream_key.course_key
        return ComponentLink.update_or_create(
            None,
            upstream_usage_key=upstream_key,
            upstream_context_key=str(upstream_key.context_key),
            downstream_usage_key=downstream_key,
            downstream_context_key=course_key,
            version_synced=1,
            downstream_customized=downstream_customized,
        ), downstream_key

    def test_downstream_customized_defaults_to_empty_list(self):
        """Creating a ComponentLink without downstream_customized stores an empty list."""
        link, _ = self._create_component_link()
        self.assertEqual(link.downstream_customized, [])

    def test_downstream_customized_stores_field_names(self):
        """Creating a ComponentLink with a list of customized fields persists them."""
        link, downstream_key = self._create_component_link(downstream_customized=['display_name', 'data'])
        self.assertEqual(link.downstream_customized, ['display_name', 'data'])

        # Round-trip from the database
        db_link = ComponentLink.objects.get(downstream_usage_key=downstream_key)
        self.assertEqual(db_link.downstream_customized, ['display_name', 'data'])

    def test_downstream_customized_update_replaces_value(self):
        """Calling update_or_create a second time with new customized fields updates the record."""
        link, downstream_key = self._create_component_link(downstream_customized=[])

        # First: no customizations
        self.assertEqual(link.downstream_customized, [])

        # Now update with some customizations
        upstream_key = link.upstream_usage_key
        course_key = link.downstream_context_key
        updated_link = ComponentLink.update_or_create(
            None,
            upstream_usage_key=upstream_key,
            upstream_context_key=str(upstream_key.context_key),
            downstream_usage_key=downstream_key,
            downstream_context_key=course_key,
            version_synced=1,
            downstream_customized=['display_name'],
        )
        self.assertEqual(updated_link.downstream_customized, ['display_name'])

        db_link = ComponentLink.objects.get(downstream_usage_key=downstream_key)
        self.assertEqual(db_link.downstream_customized, ['display_name'])

    def test_no_downstream_is_modified_field(self):
        """The old boolean downstream_is_modified field must not exist on ComponentLink."""
        link, _ = self._create_component_link()
        self.assertFalse(hasattr(link, 'downstream_is_modified'))


@skip_unless_cms
class ContainerLinkDownstreamCustomizedTest(TestCase):
    """
    Tests for the downstream_customized field on ContainerLink.
    """

    def _create_container_link(self, downstream_customized=None):
        upstream_key = _library_container_key()
        downstream_key = _container_usage_key()
        course_key = downstream_key.course_key
        return ContainerLink.update_or_create(
            None,
            upstream_container_key=upstream_key,
            upstream_context_key=str(upstream_key.context_key),
            downstream_usage_key=downstream_key,
            downstream_context_key=course_key,
            version_synced=1,
            downstream_customized=downstream_customized,
        ), downstream_key

    def test_downstream_customized_defaults_to_empty_list(self):
        """Creating a ContainerLink without downstream_customized stores an empty list."""
        link, _ = self._create_container_link()
        self.assertEqual(link.downstream_customized, [])

    def test_downstream_customized_stores_field_names(self):
        """Creating a ContainerLink with a list of customized fields persists them."""
        link, downstream_key = self._create_container_link(downstream_customized=['display_name'])
        self.assertEqual(link.downstream_customized, ['display_name'])

        db_link = ContainerLink.objects.get(downstream_usage_key=downstream_key)
        self.assertEqual(db_link.downstream_customized, ['display_name'])

    def test_downstream_customized_update_replaces_value(self):
        """Calling update_or_create a second time with new customized fields updates the record."""
        link, downstream_key = self._create_container_link(downstream_customized=[])
        upstream_key = link.upstream_container_key
        course_key = link.downstream_context_key

        updated_link = ContainerLink.update_or_create(
            None,
            upstream_container_key=upstream_key,
            upstream_context_key=str(upstream_key.context_key),
            downstream_usage_key=downstream_key,
            downstream_context_key=course_key,
            version_synced=1,
            downstream_customized=['display_name', 'other_field'],
        )
        self.assertEqual(updated_link.downstream_customized, ['display_name', 'other_field'])

        db_link = ContainerLink.objects.get(downstream_usage_key=downstream_key)
        self.assertEqual(db_link.downstream_customized, ['display_name', 'other_field'])

    def test_no_downstream_is_modified_field(self):
        """The old boolean downstream_is_modified field must not exist on ContainerLink."""
        link, _ = self._create_container_link()
        self.assertFalse(hasattr(link, 'downstream_is_modified'))
