"""
Tests verifying that SAML configuration signal handlers run unconditionally,
without requiring any feature toggle to be enabled.

These tests assert the behavior introduced when ENABLE_SAML_CONFIG_SIGNAL_HANDLERS
was removed and the signal handler logic became always-active.
"""

from unittest import mock

from django.contrib.sites.models import Site
from django.test import TestCase

from common.djangoapps.third_party_auth.models import SAMLProviderConfig
from common.djangoapps.third_party_auth.tests.factories import (
    SAMLConfigurationFactory,
    SAMLProviderConfigFactory,
)


class TestSAMLSignalHandlersUnconditional(TestCase):
    """
    Tests that the post_save signal handler for SAMLConfiguration always runs
    provider config updates without relying on any feature toggle.
    """

    def setUp(self):
        self.site = Site.objects.get_or_create(domain='signal-test.example.com', name='Signal Test Site')[0]
        self.existing_saml_config = SAMLConfigurationFactory(
            site=self.site,
            slug='myslug',
            entity_id='https://original.example.com',
        )
        self.provider = SAMLProviderConfigFactory(
            slug='my-provider',
            site=self.site,
            saml_configuration=self.existing_saml_config,
        )

    def test_provider_config_updated_without_toggle(self):
        """
        Saving a new SAMLConfiguration should update existing SAMLProviderConfig
        references even without any feature toggle override.

        Before the fix the handler was gated by ENABLE_SAML_CONFIG_SIGNAL_HANDLERS
        (default False), so providers would NOT be updated in a default environment.
        After the fix the handler always runs and providers ARE updated.
        """
        new_saml_config = SAMLConfigurationFactory(
            site=self.site,
            slug='myslug',
            entity_id='https://updated.example.com',
        )

        current_provider = SAMLProviderConfig.objects.current_set().get(slug='my-provider')
        self.assertEqual(
            current_provider.saml_configuration_id,
            new_saml_config.id,
            "Provider should point to the new SAMLConfiguration after unconditional handler runs.",
        )

    @mock.patch('common.djangoapps.third_party_auth.signals.handlers.set_custom_attribute')
    def test_enabled_attribute_not_set(self, mock_set_custom_attribute):
        """
        The saml_config_signal.enabled custom attribute must no longer be emitted.

        The old code set 'saml_config_signal.enabled' reflecting the toggle state.
        After removing the toggle the attribute should not appear at all.
        """
        SAMLConfigurationFactory(
            site=self.site,
            slug='myslug',
            entity_id='https://another.example.com',
        )

        attribute_names = [c[1][0] for c in mock_set_custom_attribute.mock_calls]
        self.assertNotIn(
            'saml_config_signal.enabled',
            attribute_names,
            "saml_config_signal.enabled attribute must not be set after toggle removal.",
        )

    @mock.patch('common.djangoapps.third_party_auth.signals.handlers.set_custom_attribute')
    def test_updated_count_set_without_toggle(self, mock_set_custom_attribute):
        """
        The saml_config_signal.updated_count attribute is set unconditionally.

        Before the fix, this attribute was only set when the toggle was True.
        After the fix it is always set, even in a default (no override) environment.
        """
        SAMLConfigurationFactory(
            site=self.site,
            slug='myslug',
            entity_id='https://count-test.example.com',
        )

        mock_set_custom_attribute.assert_any_call('saml_config_signal.updated_count', 1)
