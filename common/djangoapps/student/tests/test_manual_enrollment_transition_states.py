"""
Tests for ManualEnrollmentAudit transition state constants and model behaviour.

Specifically covers the bug where ALLOWEDTOENROLL_TO_UNENROLLED held the wrong
string value ('from allowed to enroll to enrolled') making it indistinguishable
from ALLOWEDTOENROLL_TO_ENROLLED.
"""
from django.test import TestCase

from common.djangoapps.student.models import (
    ALLOWEDTOENROLL_TO_ENROLLED,
    ALLOWEDTOENROLL_TO_UNENROLLED,
    ManualEnrollmentAudit,
    CourseEnrollment,
)
from common.djangoapps.student.tests.factories import UserFactory
from xmodule.modulestore.tests.django_utils import SharedModuleStoreTestCase
from xmodule.modulestore.tests.factories import CourseFactory


class TestAllowedToEnrollTransitionStateConstants(TestCase):
    """
    Unit tests for the ALLOWEDTOENROLL_TO_UNENROLLED and ALLOWEDTOENROLL_TO_ENROLLED
    string constants to ensure they are distinct and carry the correct values.
    """

    def test_allowedtoenroll_to_unenrolled_constant_value(self):
        """
        ALLOWEDTOENROLL_TO_UNENROLLED must equal 'from allowed to enroll to unenrolled'.
        Before the fix it incorrectly held 'from allowed to enroll to enrolled'.
        """
        assert ALLOWEDTOENROLL_TO_UNENROLLED == 'from allowed to enroll to unenrolled'

    def test_allowedtoenroll_to_enrolled_constant_value(self):
        """
        ALLOWEDTOENROLL_TO_ENROLLED must equal 'from allowed to enroll to enrolled'.
        """
        assert ALLOWEDTOENROLL_TO_ENROLLED == 'from allowed to enroll to enrolled'

    def test_transition_constants_are_distinct(self):
        """
        ALLOWEDTOENROLL_TO_UNENROLLED and ALLOWEDTOENROLL_TO_ENROLLED must not be
        equal.  When the typo was present both constants resolved to the same string,
        making it impossible to distinguish the two transition directions.
        """
        assert ALLOWEDTOENROLL_TO_UNENROLLED \!= ALLOWEDTOENROLL_TO_ENROLLED


class TestManualEnrollmentAuditTransitionStateStorage(SharedModuleStoreTestCase):
    """
    Integration tests that verify the ALLOWEDTOENROLL_TO_UNENROLLED value is
    persisted correctly and can be retrieved from the database.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.course = CourseFactory()
        cls.user = UserFactory()
        cls.instructor = UserFactory(username='instructor_ts', is_staff=True)

    def test_allowedtoenroll_to_unenrolled_stored_and_retrieved(self):
        """
        A ManualEnrollmentAudit row created with ALLOWEDTOENROLL_TO_UNENROLLED should
        store and return the correct string value, not the 'enrolled' typo value.
        """
        enrollment = CourseEnrollment.enroll(self.user, self.course.id)  # lint-amnesty, pylint: disable=no-member
        audit = ManualEnrollmentAudit.create_manual_enrollment_audit(
            self.instructor,
            self.user.email,
            ALLOWEDTOENROLL_TO_UNENROLLED,
            'unenrolling a previously-allowed user',
            enrollment,
        )
        stored = ManualEnrollmentAudit.objects.get(pk=audit.pk)
        assert stored.state_transition == 'from allowed to enroll to unenrolled'

    def test_allowedtoenroll_to_unenrolled_distinct_from_enrolled_in_db(self):
        """
        Two audit rows - one for ALLOWEDTOENROLL_TO_ENROLLED and one for
        ALLOWEDTOENROLL_TO_UNENROLLED - must be distinguishable when queried.
        Before the fix both rows would carry the same string, collapsing two
        logically different transitions into one.
        """
        enrollment = CourseEnrollment.enroll(self.user, self.course.id)  # lint-amnesty, pylint: disable=no-member

        ManualEnrollmentAudit.create_manual_enrollment_audit(
            self.instructor,
            self.user.email,
            ALLOWEDTOENROLL_TO_ENROLLED,
            'enrolling an allowed user',
            enrollment,
        )
        ManualEnrollmentAudit.create_manual_enrollment_audit(
            self.instructor,
            self.user.email,
            ALLOWEDTOENROLL_TO_UNENROLLED,
            'unenrolling an allowed user',
            enrollment,
        )

        enrolled_count = ManualEnrollmentAudit.objects.filter(
            enrollment=enrollment,
            state_transition=ALLOWEDTOENROLL_TO_ENROLLED,
        ).count()
        unenrolled_count = ManualEnrollmentAudit.objects.filter(
            enrollment=enrollment,
            state_transition=ALLOWEDTOENROLL_TO_UNENROLLED,
        ).count()

        assert enrolled_count == 1
        assert unenrolled_count == 1
