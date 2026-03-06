"""
Tests for MariaDB UUID field conversion migration functions (entitlements).

Verifies that apply_mariadb_migration / reverse_mariadb_migration in
0017_mariadb_uuid_conversion correctly gate on MariaDB, skip non-MySQL
and plain-MySQL backends, and issue the expected ALTER TABLE statements.
"""

import importlib
from unittest.mock import MagicMock

from django.test import SimpleTestCase

_mod = importlib.import_module(
    "common.djangoapps.entitlements.migrations.0017_mariadb_uuid_conversion"
)
apply_mariadb_migration = _mod.apply_mariadb_migration
reverse_mariadb_migration = _mod.reverse_mariadb_migration


def _make_schema_editor(vendor, version_string):
    """Return a mock schema_editor whose connection mimics the given vendor/version."""
    cursor_mock = MagicMock()
    cursor_mock.__enter__ = lambda s: s
    cursor_mock.__exit__ = MagicMock(return_value=False)
    cursor_mock.fetchone.return_value = (version_string,)

    connection = MagicMock()
    connection.vendor = vendor
    connection.cursor.return_value = cursor_mock

    schema_editor = MagicMock()
    schema_editor.connection = connection
    return schema_editor, cursor_mock


class TestApplyMariadbMigrationEntitlements(SimpleTestCase):
    """Unit tests for apply_mariadb_migration in the entitlements migration."""

    def test_skips_non_mysql_backend(self):
        """Migration must be a no-op when the database vendor is not mysql."""
        schema_editor, cursor_mock = _make_schema_editor("postgresql", "14.0")
        apply_mariadb_migration(apps=None, schema_editor=schema_editor)
        cursor_mock.execute.assert_not_called()

    def test_skips_plain_mysql(self):
        """Migration must be a no-op when the backend is MySQL (not MariaDB)."""
        schema_editor, cursor_mock = _make_schema_editor("mysql", "8.0.35")
        apply_mariadb_migration(apps=None, schema_editor=schema_editor)
        alter_calls = [c for c in cursor_mock.execute.call_args_list if "ALTER" in str(c)]
        self.assertEqual(alter_calls, [])

    def test_applies_alter_table_on_mariadb(self):
        """Migration must issue all four ALTER TABLE statements on MariaDB."""
        schema_editor, cursor_mock = _make_schema_editor("mysql", "10.6.12-MariaDB")
        apply_mariadb_migration(apps=None, schema_editor=schema_editor)
        executed = [c.args[0] for c in cursor_mock.execute.call_args_list]
        self.assertTrue(
            any("MODIFY uuid uuid NOT NULL" in s and "entitlements_courseentitlement" in s for s in executed)
        )
        self.assertTrue(
            any("MODIFY course_uuid uuid NOT NULL" in s and "entitlements_courseentitlement" in s for s in executed)
        )
        self.assertTrue(
            any("MODIFY uuid uuid NOT NULL" in s and "entitlements_historicalcourseentitlement" in s for s in executed)
        )
        self.assertTrue(
            any("MODIFY course_uuid uuid NOT NULL" in s and "entitlements_historicalcourseentitlement" in s for s in executed)
        )

    def test_version_check_is_case_insensitive(self):
        """'MariaDB' substring check must be case-insensitive."""
        schema_editor, cursor_mock = _make_schema_editor("mysql", "10.11.0-MARIADB-log")
        apply_mariadb_migration(apps=None, schema_editor=schema_editor)
        alter_calls = [c for c in cursor_mock.execute.call_args_list if "ALTER" in str(c)]
        self.assertEqual(len(alter_calls), 4)


class TestReverseMariadbMigrationEntitlements(SimpleTestCase):
    """Unit tests for reverse_mariadb_migration in the entitlements migration."""

    def test_skips_non_mysql_backend(self):
        """Reverse migration must be a no-op when the database vendor is not mysql."""
        schema_editor, cursor_mock = _make_schema_editor("sqlite3", "3.39.0")
        reverse_mariadb_migration(apps=None, schema_editor=schema_editor)
        cursor_mock.execute.assert_not_called()

    def test_skips_plain_mysql(self):
        """Reverse migration must be a no-op on plain MySQL."""
        schema_editor, cursor_mock = _make_schema_editor("mysql", "8.0.35")
        reverse_mariadb_migration(apps=None, schema_editor=schema_editor)
        alter_calls = [c for c in cursor_mock.execute.call_args_list if "ALTER" in str(c)]
        self.assertEqual(alter_calls, [])

    def test_reverts_to_char32_on_mariadb(self):
        """Reverse migration must issue ALTER TABLE back to char(32) on MariaDB."""
        schema_editor, cursor_mock = _make_schema_editor("mysql", "10.6.12-MariaDB")
        reverse_mariadb_migration(apps=None, schema_editor=schema_editor)
        executed = [c.args[0] for c in cursor_mock.execute.call_args_list]
        self.assertTrue(
            any("MODIFY uuid char(32) NOT NULL" in s and "entitlements_courseentitlement" in s for s in executed)
        )
        self.assertTrue(
            any("MODIFY course_uuid char(32) NOT NULL" in s and "entitlements_courseentitlement" in s for s in executed)
        )
        self.assertTrue(
            any("MODIFY uuid char(32) NOT NULL" in s and "entitlements_historicalcourseentitlement" in s for s in executed)
        )
        self.assertTrue(
            any("MODIFY course_uuid char(32) NOT NULL" in s and "entitlements_historicalcourseentitlement" in s for s in executed)
        )
