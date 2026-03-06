# pylint: disable=missing-docstring
"""
Tests verifying that legacy cs_comments_service references have been removed
from the django_comment_common module.  These tests are expected to FAIL before
the removal commit and PASS after it.
"""

import pytest
from django.test import TestCase


class PerformRequestRemovedTest(TestCase):
    """
    Verify that the perform_request helper, which relied on ForumsConfig to
    obtain credentials for the legacy Ruby cs_comments_service, has been
    removed from comment_client.utils.
    """

    def test_perform_request_not_importable(self):
        import openedx.core.djangoapps.django_comment_common.comment_client.utils as utils
        assert not hasattr(utils, 'perform_request'), (
            "perform_request should have been removed from comment_client.utils "
            "as part of the cs_comments_service cleanup"
        )

    def test_check_forum_heartbeat_not_importable(self):
        import openedx.core.djangoapps.django_comment_common.comment_client.utils as utils
        assert not hasattr(utils, 'check_forum_heartbeat'), (
            "check_forum_heartbeat should have been removed from comment_client.utils "
            "as part of the cs_comments_service cleanup"
        )


class RetrieveAllRemovedTest(TestCase):
    """
    Verify that Model.retrieve_all, which delegated to perform_request for
    bulk-listing resources from the legacy service, has been removed.
    """

    def test_retrieve_all_not_present_on_model(self):
        from openedx.core.djangoapps.django_comment_common.comment_client.models import Model
        assert not hasattr(Model, 'retrieve_all'), (
            "Model.retrieve_all should have been removed because it relied on "
            "the legacy perform_request helper"
        )


class ForumsConfigAdminRemovedTest(TestCase):
    """
    Verify that ForumsConfig is no longer registered with the Django admin site.
    The admin.py file that registered it has been deleted as part of the
    cs_comments_service removal.
    """

    def test_forums_config_not_registered_in_admin(self):
        from django.contrib import admin
        from openedx.core.djangoapps.django_comment_common.models import ForumsConfig
        assert ForumsConfig not in admin.site._registry, (
            "ForumsConfig should no longer be registered in the Django admin "
            "site after the removal of django_comment_common/admin.py"
        )


class ForumsConfigUrlRemovedTest(TestCase):
    """
    Verify that the /config/forums endpoint is no longer present in the LMS
    URL configuration.  This endpoint exposed ForumsConfig via the
    ConfigurationModelCurrentAPIView and is no longer needed.
    """

    def test_config_forums_url_not_present(self):
        from django.urls import resolve, Resolver404
        with pytest.raises(Resolver404):
            resolve('/config/forums')
