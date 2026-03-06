"""
Tests covering social-auth-core compatibility changes:
- EdXSAMLIdentityProvider now requires a backend argument (new social-auth-core signature)
- EdXSAMLIdentityProvider.get_attr accepts a tuple of default_attributes
- SAMLAuthBackend.get_user_id catches AuthInvalidParameter
"""

from unittest import mock

from social_core.exceptions import AuthInvalidParameter

from common.djangoapps.third_party_auth.dummy import DummyBackend
from common.djangoapps.third_party_auth.exceptions import IncorrectConfigurationException
from common.djangoapps.third_party_auth.saml import EdXSAMLIdentityProvider, SAMLAuthBackend
from common.djangoapps.third_party_auth.tests.testutil import SAMLTestCase


class TestEdXSAMLIdentityProviderBackendArg(SAMLTestCase):
    """
    Test that EdXSAMLIdentityProvider accepts a backend as the first argument,
    matching the new social-auth-core SAMLIdentityProvider constructor signature.
    """

    def _make_idp(self, conf=None):
        if conf is None:
            conf = {'attr_defaults': {}}
        return EdXSAMLIdentityProvider(DummyBackend, 'test-idp', **conf)

    def test_instantiation_with_backend_arg(self):
        """
        EdXSAMLIdentityProvider can be instantiated with a backend as first arg.
        """
        idp = self._make_idp()
        assert idp.name == 'test-idp'

    def test_get_attr_with_tuple_defaults_found_in_attributes(self):
        """
        get_attr returns the first matching default attribute value when conf_key is absent.
        """
        idp = self._make_idp()
        attributes = {'urn:oid:1.2.3': ['alice']}
        result = idp.get_attr(attributes, 'attr_username', ('urn:oid:1.2.3',))
        assert result == 'alice'

    def test_get_attr_with_tuple_defaults_uses_first_match(self):
        """
        get_attr iterates the tuple of default_attributes and returns the first match.
        """
        idp = self._make_idp()
        attributes = {'urn:oid:9.9.9': ['bob']}
        result = idp.get_attr(attributes, 'attr_username', ('urn:oid:1.2.3', 'urn:oid:9.9.9'))
        assert result == 'bob'

    def test_get_attr_with_conf_key_override(self):
        """
        get_attr uses conf[conf_key] when present, ignoring default_attributes.
        """
        conf = {'attr_defaults': {}, 'attr_username': 'custom_urn'}
        idp = self._make_idp(conf)
        attributes = {'custom_urn': ['carol']}
        result = idp.get_attr(attributes, 'attr_username', ('urn:oid:1.2.3',))
        assert result == 'carol'

    def test_get_attr_falls_back_to_attr_defaults_when_key_missing(self):
        """
        get_attr returns attr_defaults value when the resolved key is not in attributes.
        """
        conf = {'attr_defaults': {'attr_username': 'fallback_user'}}
        idp = self._make_idp(conf)
        attributes = {}
        result = idp.get_attr(attributes, 'attr_username', ('urn:oid:1.2.3',))
        assert result == 'fallback_user'

    def test_get_attr_returns_none_when_no_match_and_no_default(self):
        """
        get_attr returns None when no attribute match and attr_defaults is empty.
        """
        idp = self._make_idp()
        attributes = {}
        result = idp.get_attr(attributes, 'attr_username', ('urn:oid:1.2.3',))
        assert result is None

    @mock.patch('common.djangoapps.third_party_auth.saml.log')
    def test_get_attr_empty_list_value_logs_warning(self, log_mock):
        """
        get_attr logs a warning and falls back to attr_defaults when attribute value is an empty list.
        """
        idp = self._make_idp({'attr_defaults': {'attr_username': None}})
        attributes = {'urn:oid:1.2.3': []}
        result = idp.get_attr(attributes, 'attr_username', ('urn:oid:1.2.3',))
        assert result is None
        log_mock.warning.assert_called_once()

    def test_get_attr_with_scalar_string_value(self):
        """
        get_attr returns a scalar string value directly (not just list[0]).
        """
        idp = self._make_idp()
        attributes = {'urn:oid:1.2.3': 'direct_value'}
        result = idp.get_attr(attributes, 'attr_username', ('urn:oid:1.2.3',))
        assert result == 'direct_value'

    def test_get_attr_missing_attr_defaults_key_does_not_raise(self):
        """
        get_attr handles conf without 'attr_defaults' gracefully (returns None instead of KeyError).
        """
        conf = {}
        idp = EdXSAMLIdentityProvider(DummyBackend, 'test-idp', **conf)
        attributes = {}
        result = idp.get_attr(attributes, 'attr_username', ('urn:oid:1.2.3',))
        assert result is None


class TestSAMLAuthBackendGetUserId(SAMLTestCase):
    """
    Test that SAMLAuthBackend.get_user_id handles AuthInvalidParameter raised by
    the updated social-auth-core base class.
    """

    @mock.patch('social_core.backends.saml.SAMLAuth.get_user_id')
    def test_get_user_id_raises_incorrect_config_on_auth_invalid_parameter(self, super_get_user_id):
        """
        When social-auth-core raises AuthInvalidParameter, get_user_id should catch it
        and raise IncorrectConfigurationException instead.
        """
        backend = SAMLAuthBackend()
        super_get_user_id.side_effect = AuthInvalidParameter(backend, 'uid')
        details = {}
        response = {'idp_name': 'test-idp'}
        with self.assertRaises(IncorrectConfigurationException):
            backend.get_user_id(details, response)

    @mock.patch('social_core.backends.saml.SAMLAuth.get_user_id')
    def test_get_user_id_raises_incorrect_config_on_key_error(self, super_get_user_id):
        """
        When the parent raises KeyError, get_user_id still raises IncorrectConfigurationException.
        """
        super_get_user_id.side_effect = KeyError('uid')
        backend = SAMLAuthBackend()
        response = {'idp_name': 'test-idp'}
        with self.assertRaises(IncorrectConfigurationException):
            backend.get_user_id({}, response)
