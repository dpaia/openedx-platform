"""
Tests that verify deprecation warnings are emitted for deprecated content library
authorization models and REST API modules.
"""

import importlib
import warnings

from django.test import TestCase


class ContentLibraryModelsDeprecationWarningTest(TestCase):
    """
    Verify that importing the content_libraries models module emits a
    DeprecationWarning about ContentLibraryPermission and related APIs.
    """

    def test_models_module_emits_deprecation_warning_on_import(self):
        """
        When the content_libraries models module is (re)loaded, a DeprecationWarning
        must be issued stating that ContentLibraryPermission and related APIs are
        deprecated.
        """
        import openedx.core.djangoapps.content_libraries.models as models_module

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", DeprecationWarning)
            importlib.reload(models_module)

        messages = [str(w.message) for w in caught if issubclass(w.category, DeprecationWarning)]
        self.assertTrue(
            any("ContentLibraryPermission" in m for m in messages),
            "Expected a DeprecationWarning mentioning 'ContentLibraryPermission', got: {}".format(messages),
        )

    def test_models_deprecation_warning_references_issue(self):
        """
        The deprecation warning message must include a reference to the tracking
        issue so callers know where to find migration guidance.
        """
        import openedx.core.djangoapps.content_libraries.models as models_module

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", DeprecationWarning)
            importlib.reload(models_module)

        messages = [str(w.message) for w in caught if issubclass(w.category, DeprecationWarning)]
        self.assertTrue(
            any("37409" in m for m in messages),
            "Expected DeprecationWarning to reference issue 37409, got: {}".format(messages),
        )


class ContentLibraryRestApiDeprecationWarningTest(TestCase):
    """
    Verify that importing the content_libraries REST API libraries module emits a
    DeprecationWarning about the team authorization REST APIs being deprecated.
    """

    def test_rest_api_libraries_module_emits_deprecation_warning_on_import(self):
        """
        When the content_libraries rest_api.libraries module is (re)loaded, a
        DeprecationWarning must be issued about the team authorization REST APIs.
        """
        import openedx.core.djangoapps.content_libraries.rest_api.libraries as libraries_module

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", DeprecationWarning)
            importlib.reload(libraries_module)

        messages = [str(w.message) for w in caught if issubclass(w.category, DeprecationWarning)]
        self.assertTrue(
            any("authorization" in m.lower() or "team" in m.lower() for m in messages),
            "Expected a DeprecationWarning about team authorization REST APIs, got: {}".format(messages),
        )

    def test_rest_api_libraries_deprecation_warning_references_issue(self):
        """
        The REST API deprecation warning message must include a reference to the
        tracking issue.
        """
        import openedx.core.djangoapps.content_libraries.rest_api.libraries as libraries_module

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", DeprecationWarning)
            importlib.reload(libraries_module)

        messages = [str(w.message) for w in caught if issubclass(w.category, DeprecationWarning)]
        self.assertTrue(
            any("37409" in m for m in messages),
            "Expected DeprecationWarning to reference issue 37409, got: {}".format(messages),
        )
