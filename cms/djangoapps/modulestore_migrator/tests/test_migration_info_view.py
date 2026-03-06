"""
Unit tests for the MigrationInfoViewSet REST API view.

These tests focus on input validation, HTTP status codes,
permission filtering, and response serialization.
Business logic (ORM queries) is mocked out.
"""
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from opaque_keys.edx.locator import CourseLocator, LibraryLocatorV2
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from cms.djangoapps.modulestore_migrator.rest_api.v1.views import MigrationInfoViewSet

User = get_user_model()


class TestMigrationInfoViewSet(TestCase):
    """
    Tests for the MigrationInfoViewSet.get() endpoint.

    Covers validation, status codes, permission filtering,
    and response shape.
    """

    def setUp(self):
        self.factory = APIRequestFactory()
        self.view = MigrationInfoViewSet.as_view()
        self.user = User.objects.create_user(
            username='testuser',
            email='testuser@test.com',
            password='password',
        )
        self.source_key_str = 'course-v1:TestOrg+TestCourse+TestRun'
        self.source_key = CourseLocator.from_string(self.source_key_str)

    def test_missing_source_keys_returns_400(self):
        """
        GET without source_keys query param must return 400 Bad Request.
        """
        request = self.factory.get('/api/modulestore_migrator/v1/migration_info/')
        force_authenticate(request, user=self.user)

        response = self.view(request)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'source_keys' in response.data.get('detail', '').lower()

    @patch('cms.djangoapps.modulestore_migrator.rest_api.v1.views.get_all_migrations_info')
    @patch('cms.djangoapps.modulestore_migrator.rest_api.v1.views.has_studio_write_access')
    def test_valid_source_key_with_access_returns_200(self, mock_has_access, mock_get_info):
        """
        A valid source key where the user has write access should be included
        in the response with a 200 OK status.
        """
        mock_has_access.return_value = True
        target_key = LibraryLocatorV2.from_string('lib:TestOrg:TestLibrary')
        mock_get_info.return_value = {
            self.source_key: [
                {
                    'key': self.source_key,
                    'migrations__target__key': str(target_key),
                    'migrations__target__title': 'Test Library',
                    'migrations__target_collection__key': 'test-collection',
                    'migrations__target_collection__title': 'Test Collection',
                }
            ]
        }

        request = self.factory.get(
            '/api/modulestore_migrator/v1/migration_info/',
            {'source_keys': [self.source_key_str]},
        )
        force_authenticate(request, user=self.user)

        response = self.view(request)

        assert response.status_code == status.HTTP_200_OK
        assert str(self.source_key) in response.data
        entries = response.data[str(self.source_key)]
        assert len(entries) == 1
        assert entries[0]['source_key'] == self.source_key_str
        assert entries[0]['target_key'] == str(target_key)
        assert entries[0]['target_title'] == 'Test Library'

    @patch('cms.djangoapps.modulestore_migrator.rest_api.v1.views.get_all_migrations_info')
    def test_invalid_source_key_silently_skipped(self, mock_get_info):
        """
        An invalid source key must be silently discarded; the view should
        return 200 with an empty result rather than raising an error.
        """
        mock_get_info.return_value = {}

        request = self.factory.get(
            '/api/modulestore_migrator/v1/migration_info/',
            {'source_keys': ['not-a-valid-key']},
        )
        force_authenticate(request, user=self.user)

        response = self.view(request)

        assert response.status_code == status.HTTP_200_OK
        mock_get_info.assert_called_once_with([])

    @patch('cms.djangoapps.modulestore_migrator.rest_api.v1.views.get_all_migrations_info')
    @patch('cms.djangoapps.modulestore_migrator.rest_api.v1.views.has_studio_write_access')
    def test_source_key_without_write_access_silently_filtered(self, mock_has_access, mock_get_info):
        """
        Source keys where the user lacks studio write access must be silently
        filtered out; the view returns 200 with an empty result.
        """
        mock_has_access.return_value = False
        mock_get_info.return_value = {}

        request = self.factory.get(
            '/api/modulestore_migrator/v1/migration_info/',
            {'source_keys': [self.source_key_str]},
        )
        force_authenticate(request, user=self.user)

        response = self.view(request)

        assert response.status_code == status.HTTP_200_OK
        mock_get_info.assert_called_once_with([])

    def test_unauthenticated_request_returns_401(self):
        """
        An unauthenticated request must be rejected with 401 Unauthorized.
        """
        request = self.factory.get(
            '/api/modulestore_migrator/v1/migration_info/',
            {'source_keys': [self.source_key_str]},
        )
        # Do NOT call force_authenticate -- leave the request unauthenticated.

        response = self.view(request)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
