"""
Tests for common.djangoapps.util.proctoring utility functions.
"""
from django.test import TestCase, override_settings

from common.djangoapps.util.proctoring import requires_escalation_email, show_review_rules


PROCTORING_BACKENDS_WITH_FLAGS = {
    'DEFAULT': 'mock',
    'mock': {
        'requires_escalation_email': True,
        'show_review_rules': False,
    },
    'mock_no_flags': {},
    'mock_both_false': {
        'requires_escalation_email': False,
        'show_review_rules': False,
    },
}

PROCTORING_BACKENDS_EMPTY = {
    'DEFAULT': 'null',
    'null': {},
}


class TestRequiresEscalationEmail(TestCase):
    """
    Tests for requires_escalation_email().
    """

    @override_settings(PROCTORING_BACKENDS=PROCTORING_BACKENDS_WITH_FLAGS)
    def test_returns_true_when_flag_set(self):
        """
        When a backend has requires_escalation_email set to True, the helper returns True.
        """
        assert requires_escalation_email('mock') is True

    @override_settings(PROCTORING_BACKENDS=PROCTORING_BACKENDS_WITH_FLAGS)
    def test_returns_false_when_flag_explicitly_false(self):
        """
        When a backend has requires_escalation_email set to False, the helper returns False.
        """
        assert requires_escalation_email('mock_both_false') is False

    @override_settings(PROCTORING_BACKENDS=PROCTORING_BACKENDS_WITH_FLAGS)
    def test_returns_false_when_flag_absent(self):
        """
        When a backend does not have the requires_escalation_email key, the default is False.
        """
        assert requires_escalation_email('mock_no_flags') is False

    @override_settings(PROCTORING_BACKENDS=PROCTORING_BACKENDS_WITH_FLAGS)
    def test_returns_false_for_unknown_provider(self):
        """
        When the provider is not listed in PROCTORING_BACKENDS at all, the default is False.
        """
        assert requires_escalation_email('nonexistent_provider') is False

    @override_settings(PROCTORING_BACKENDS=PROCTORING_BACKENDS_EMPTY)
    def test_returns_false_for_empty_config(self):
        """
        When only the null backend is configured, requires_escalation_email is False for it.
        """
        assert requires_escalation_email('null') is False


class TestShowReviewRules(TestCase):
    """
    Tests for show_review_rules().
    """

    @override_settings(PROCTORING_BACKENDS=PROCTORING_BACKENDS_WITH_FLAGS)
    def test_returns_false_when_flag_set_to_false(self):
        """
        When a backend has show_review_rules set to False, the helper returns False.
        """
        assert show_review_rules('mock') is False

    @override_settings(PROCTORING_BACKENDS=PROCTORING_BACKENDS_WITH_FLAGS)
    def test_returns_true_when_flag_absent(self):
        """
        When a backend does not have the show_review_rules key, the default is True.
        """
        assert show_review_rules('mock_no_flags') is True

    @override_settings(PROCTORING_BACKENDS=PROCTORING_BACKENDS_WITH_FLAGS)
    def test_returns_false_for_both_false_backend(self):
        """
        When show_review_rules is explicitly False, the helper returns False.
        """
        assert show_review_rules('mock_both_false') is False

    @override_settings(PROCTORING_BACKENDS=PROCTORING_BACKENDS_WITH_FLAGS)
    def test_returns_true_for_unknown_provider(self):
        """
        When the provider is not listed in PROCTORING_BACKENDS at all, the default is True.
        """
        assert show_review_rules('nonexistent_provider') is True

    @override_settings(PROCTORING_BACKENDS=PROCTORING_BACKENDS_EMPTY)
    def test_returns_true_for_empty_config(self):
        """
        When only the null backend is configured, show_review_rules defaults to True.
        """
        assert show_review_rules('null') is True


class TestGetRequiresEscalationEmailProviders(TestCase):
    """
    Tests for xmodule.course_block.get_requires_escalation_email_providers().
    """

    @override_settings(
        PROCTORING_BACKENDS={
            'DEFAULT': 'mock',
            'mock': {'requires_escalation_email': True},
            'other': {},
        }
    )
    def test_includes_provider_with_flag_set(self):
        """
        Providers with requires_escalation_email=True appear in the returned list.
        """
        from xmodule.course_block import get_requires_escalation_email_providers
        result = get_requires_escalation_email_providers()
        assert 'mock' in result

    @override_settings(
        PROCTORING_BACKENDS={
            'DEFAULT': 'mock',
            'mock': {'requires_escalation_email': True},
            'other': {},
        }
    )
    def test_excludes_provider_without_flag(self):
        """
        Providers without requires_escalation_email (or set to False) do not appear.
        """
        from xmodule.course_block import get_requires_escalation_email_providers
        result = get_requires_escalation_email_providers()
        assert 'other' not in result

    @override_settings(
        PROCTORING_BACKENDS={
            'DEFAULT': 'mock',
            'mock': {},
        }
    )
    def test_always_includes_lti_external(self):
        """
        lti_external is always included in the returned list regardless of backend config.
        """
        from xmodule.course_block import get_requires_escalation_email_providers
        result = get_requires_escalation_email_providers()
        assert 'lti_external' in result

    @override_settings(
        PROCTORING_BACKENDS={
            'DEFAULT': 'mock',
            'mock': {'requires_escalation_email': True},
            'alpha': {'requires_escalation_email': True},
        }
    )
    def test_result_is_sorted(self):
        """
        The returned list is sorted alphabetically.
        """
        from xmodule.course_block import get_requires_escalation_email_providers
        result = get_requires_escalation_email_providers()
        assert result == sorted(result)

    @override_settings(
        PROCTORING_BACKENDS={
            'DEFAULT': 'null',
        }
    )
    def test_excludes_default_key(self):
        """
        The 'DEFAULT' key is not treated as a provider name.
        """
        from xmodule.course_block import get_requires_escalation_email_providers
        result = get_requires_escalation_email_providers()
        assert 'DEFAULT' not in result
