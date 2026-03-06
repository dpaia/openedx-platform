"""
Tests for signal handlers in course apps.
"""
from unittest import mock

from django.test import TestCase
from opaque_keys.edx.locator import CourseLocator

from ..handlers import update_course_apps


class UpdateCourseAppsHandlerTest(TestCase):
    """
    Tests for the update_course_apps signal handler.
    """

    def setUp(self):
        super().setUp()
        self.course_key = CourseLocator(org="org", course="course", run="run")

    @mock.patch("openedx.core.djangoapps.course_apps.handlers.update_course_apps_status")
    def test_task_not_dispatched_before_commit(self, mock_task):
        """
        The Celery task must not be dispatched immediately when the signal fires;
        it must be deferred via transaction.on_commit so that in-flight database
        writes are visible to the task when it eventually runs.
        """
        update_course_apps(sender=None, course_key=self.course_key)
        # Task must NOT have been called yet (we are still inside the transaction)
        mock_task.delay.assert_not_called()

    @mock.patch("openedx.core.djangoapps.course_apps.handlers.update_course_apps_status")
    def test_task_dispatched_after_transaction_commit(self, mock_task):
        """
        After the transaction commits, the Celery task should be dispatched
        with the string representation of the course key.
        """
        # TestCase wraps each test in a transaction that is never committed,
        # so captureOnCommitCallbacks(execute=True) simulates an actual commit.
        with self.captureOnCommitCallbacks(execute=True):
            update_course_apps(sender=None, course_key=self.course_key)

        mock_task.delay.assert_called_once_with(str(self.course_key))
