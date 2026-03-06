"""
Tests for lms.djangoapps.courseware.fields custom Django field types.
"""
from unittest.mock import MagicMock

from django.test import TestCase

from lms.djangoapps.courseware.fields import UnsignedBigIntAutoField


def _make_connection(engine):
    """Return a mock connection object whose settings_dict ENGINE equals *engine*."""
    conn = MagicMock()
    conn.settings_dict = {'ENGINE': engine}
    return conn


class UnsignedBigIntAutoFieldDbTypeTest(TestCase):
    """Tests for UnsignedBigIntAutoField.db_type()."""

    def setUp(self):
        super().setUp()
        self.field = UnsignedBigIntAutoField(primary_key=True)

    def test_db_type_mysql(self):
        conn = _make_connection('django.db.backends.mysql')
        assert self.field.db_type(conn) == 'bigint UNSIGNED AUTO_INCREMENT'

    def test_db_type_sqlite(self):
        conn = _make_connection('django.db.backends.sqlite3')
        assert self.field.db_type(conn) == 'integer'

    def test_db_type_postgresql_psycopg2(self):
        """The legacy backend name must still resolve to BIGSERIAL."""
        conn = _make_connection('django.db.backends.postgresql_psycopg2')
        assert self.field.db_type(conn) == 'BIGSERIAL'

    def test_db_type_postgresql_modern(self):
        """The modern backend name (without _psycopg2) must also resolve to BIGSERIAL."""
        conn = _make_connection('django.db.backends.postgresql')
        assert self.field.db_type(conn) == 'BIGSERIAL'

    def test_db_type_postgresql_psycopg3_style(self):
        """A psycopg3-style backend string containing 'postgresql' must resolve to BIGSERIAL."""
        conn = _make_connection('django_psycopg.backends.postgresql')
        assert self.field.db_type(conn) == 'BIGSERIAL'

    def test_db_type_unknown_engine(self):
        conn = _make_connection('some.unknown.backend')
        assert self.field.db_type(conn) is None


class UnsignedBigIntAutoFieldRelDbTypeTest(TestCase):
    """Tests for UnsignedBigIntAutoField.rel_db_type()."""

    def setUp(self):
        super().setUp()
        self.field = UnsignedBigIntAutoField(primary_key=True)

    def test_rel_db_type_mysql(self):
        conn = _make_connection('django.db.backends.mysql')
        assert self.field.rel_db_type(conn) == 'bigint UNSIGNED'

    def test_rel_db_type_sqlite(self):
        conn = _make_connection('django.db.backends.sqlite3')
        assert self.field.rel_db_type(conn) == 'integer'

    def test_rel_db_type_postgresql_psycopg2(self):
        """Legacy psycopg2 backend must return BIGSERIAL."""
        conn = _make_connection('django.db.backends.postgresql_psycopg2')
        assert self.field.rel_db_type(conn) == 'BIGSERIAL'

    def test_rel_db_type_postgresql_modern(self):
        """Modern postgresql backend must return BIGSERIAL."""
        conn = _make_connection('django.db.backends.postgresql')
        assert self.field.rel_db_type(conn) == 'BIGSERIAL'

    def test_rel_db_type_unknown_engine(self):
        conn = _make_connection('some.unknown.backend')
        assert self.field.rel_db_type(conn) is None
