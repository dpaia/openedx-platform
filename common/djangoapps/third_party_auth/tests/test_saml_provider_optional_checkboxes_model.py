"""
Tests for SAMLProviderConfig.skip_registration_optional_checkboxes field and its
integration with the registration form factory.
"""

from unittest import mock

from django.test import TestCase, override_settings
from django.test.client import RequestFactory

from common.djangoapps.third_party_auth.models import SAMLProviderConfig
from common.djangoapps.third_party_auth.tests.factories import SAMLProviderConfigFactory
from common.djangoapps.third_party_auth.tests.testutil import simulate_running_pipeline
from openedx.core.djangoapps.user_authn.views.registration_form import RegistrationFormFactory


class SAMLProviderConfigSkipCheckboxesFieldTest(TestCase):
    """
    Tests for the SAMLProviderConfig.skip_registration_optional_checkboxes model field.
    """

    def test_field_default_is_false(self):
        """
        New SAMLProviderConfig records should default skip_registration_optional_checkboxes to False.
        """
        provider = SAMLProviderConfigFactory()
        self.assertFalse(provider.skip_registration_optional_checkboxes)

    def test_field_can_be_set_to_true(self):
        """
        SAMLProviderConfig records can be created with skip_registration_optional_checkboxes=True.
        """
        provider = SAMLProviderConfigFactory(skip_registration_optional_checkboxes=True)
        self.assertTrue(provider.skip_registration_optional_checkboxes)

    def test_field_persists_to_database(self):
        """
        The skip_registration_optional_checkboxes value is persisted and retrieved correctly.
        """
        provider = SAMLProviderConfigFactory(skip_registration_optional_checkboxes=True)
        reloaded = SAMLProviderConfig.objects.get(pk=provider.pk)
        self.assertTrue(reloaded.skip_registration_optional_checkboxes)

    def test_field_false_persists_to_database(self):
        """
        A False skip_registration_optional_checkboxes value is persisted correctly.
        """
        provider = SAMLProviderConfigFactory(skip_registration_optional_checkboxes=False)
        reloaded = SAMLProviderConfig.objects.get(pk=provider.pk)
        self.assertFalse(reloaded.skip_registration_optional_checkboxes)

    def test_field_can_be_updated(self):
        """
        The skip_registration_optional_checkboxes field can be updated on an existing record.
        """
        provider = SAMLProviderConfigFactory(skip_registration_optional_checkboxes=False)
        provider.skip_registration_optional_checkboxes = True
        provider.save()
        reloaded = SAMLProviderConfig.objects.get(pk=provider.pk)
        self.assertTrue(reloaded.skip_registration_optional_checkboxes)


class RegistrationFormFactorySkipCheckboxesTest(TestCase):
    """
    Tests for RegistrationFormFactory behavior when SAMLProviderConfig
    has skip_registration_optional_checkboxes enabled.
    """

    def _make_request(self):
        """Create a request with a session attached."""
        from importlib import import_module
        from django.conf import settings as django_settings

        factory = RequestFactory()
        request = factory.get('/register')
        engine = import_module(django_settings.SESSION_ENGINE)
        request.session = engine.SessionStore(None)
        return request

    @override_settings(
        MARKETING_EMAILS_OPT_IN=True,
        REGISTRATION_EXTRA_FIELDS={},
        REGISTRATION_FIELD_ORDER=[],
    )
    @mock.patch(
        'openedx.core.djangoapps.user_authn.views.registration_form.third_party_auth.is_enabled',
        return_value=True,
    )
    def test_marketing_field_absent_when_skip_checkboxes_true(self, _mock_is_enabled):
        """
        When the running SAML pipeline provider has skip_registration_optional_checkboxes=True,
        the marketing_emails_opt_in field must not appear in the registration form.
        """
        provider = SAMLProviderConfigFactory(skip_registration_optional_checkboxes=True)

        with simulate_running_pipeline(
            'openedx.core.djangoapps.user_authn.views.registration_form.third_party_auth.pipeline',
            'tpa-saml',
            idp_name=provider.slug,
        ):
            request = self._make_request()
            form_desc = RegistrationFormFactory().get_registration_form(request)

        field_names = [f['name'] for f in form_desc.fields]
        self.assertNotIn(
            'marketing_emails_opt_in',
            field_names,
            "marketing_emails_opt_in must be absent when skip_registration_optional_checkboxes=True",
        )

    @override_settings(
        MARKETING_EMAILS_OPT_IN=True,
        REGISTRATION_EXTRA_FIELDS={},
        REGISTRATION_FIELD_ORDER=[],
    )
    @mock.patch(
        'openedx.core.djangoapps.user_authn.views.registration_form.third_party_auth.is_enabled',
        return_value=True,
    )
    def test_marketing_field_present_when_skip_checkboxes_false(self, _mock_is_enabled):
        """
        When the running SAML pipeline provider has skip_registration_optional_checkboxes=False,
        the marketing_emails_opt_in field must still appear in the registration form.
        """
        provider = SAMLProviderConfigFactory(skip_registration_optional_checkboxes=False)

        with simulate_running_pipeline(
            'openedx.core.djangoapps.user_authn.views.registration_form.third_party_auth.pipeline',
            'tpa-saml',
            idp_name=provider.slug,
        ):
            request = self._make_request()
            form_desc = RegistrationFormFactory().get_registration_form(request)

        field_names = [f['name'] for f in form_desc.fields]
        self.assertIn(
            'marketing_emails_opt_in',
            field_names,
            "marketing_emails_opt_in must be present when skip_registration_optional_checkboxes=False",
        )

    @override_settings(
        MARKETING_EMAILS_OPT_IN=True,
        REGISTRATION_EXTRA_FIELDS={},
        REGISTRATION_FIELD_ORDER=[],
    )
    @mock.patch(
        'openedx.core.djangoapps.user_authn.views.registration_form.third_party_auth.is_enabled',
        return_value=True,
    )
    def test_get_saml_provider_config_returns_provider_from_pipeline(self, _mock_is_enabled):
        """
        _get_saml_provider_config returns the correct SAMLProviderConfig
        when a matching pipeline is running.
        """
        provider = SAMLProviderConfigFactory(skip_registration_optional_checkboxes=True)

        with simulate_running_pipeline(
            'openedx.core.djangoapps.user_authn.views.registration_form.third_party_auth.pipeline',
            'tpa-saml',
            idp_name=provider.slug,
        ):
            request = self._make_request()
            form_factory = RegistrationFormFactory()
            form_factory.request = request
            saml_config = form_factory._get_saml_provider_config()  # pylint: disable=protected-access

        self.assertIsNotNone(saml_config)
        self.assertEqual(saml_config.slug, provider.slug)
        self.assertTrue(saml_config.skip_registration_optional_checkboxes)

    @override_settings(
        MARKETING_EMAILS_OPT_IN=False,
        REGISTRATION_EXTRA_FIELDS={},
        REGISTRATION_FIELD_ORDER=[],
    )
    def test_get_saml_provider_config_returns_none_when_tpa_disabled(self):
        """
        _get_saml_provider_config returns None when third_party_auth is disabled.
        """
        request = self._make_request()
        form_factory = RegistrationFormFactory()
        form_factory.request = request
        with mock.patch(
            'openedx.core.djangoapps.user_authn.views.registration_form.third_party_auth.is_enabled',
            return_value=False,
        ):
            result = form_factory._get_saml_provider_config()  # pylint: disable=protected-access
        self.assertIsNone(result)
