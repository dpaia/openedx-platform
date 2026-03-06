"""
Tests that COURSE_PASSING_STATUS_UPDATED and CCX_COURSE_PASSING_STATUS_UPDATED events
include the full name from user.profile.name when User.first_name and User.last_name
are blank (the standard Open edX convention for storing names).
"""

from unittest import mock

from ccx_keys.locator import CCXLocator
from openedx_events.learning.data import (
    UserData,
    UserPersonalData,
)
from openedx_events.learning.signals import (
    CCX_COURSE_PASSING_STATUS_UPDATED,
    COURSE_PASSING_STATUS_UPDATED,
)
from openedx_events.tests.utils import OpenEdxEventsTestMixin

from common.djangoapps.student.tests.factories import AdminFactory, UserFactory
from lms.djangoapps.ccx.models import CustomCourseForEdX
from lms.djangoapps.grades.course_grade_factory import CourseGradeFactory
from lms.djangoapps.grades.tests.utils import mock_passing_grade
from xmodule.modulestore.tests.django_utils import SharedModuleStoreTestCase
from xmodule.modulestore.tests.factories import CourseFactory


class CoursePassingStatusProfileNameTest(SharedModuleStoreTestCase, OpenEdxEventsTestMixin):
    """
    Tests that COURSE_PASSING_STATUS_UPDATED emits the profile name for users who have
    blank first_name/last_name but a name stored in user.profile.name.

    In Open edX the convention is to store the user's full name in UserProfile.name
    and leave the standard Django User first_name/last_name fields blank. This test
    verifies that the event carries the correct name in that scenario.
    """

    ENABLED_OPENEDX_EVENTS = [
        "org.openedx.learning.course.passing.status.updated.v1",
    ]

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.start_events_isolation()

    def setUp(self):
        super().setUp()
        self.course = CourseFactory.create()
        # Create a user with blank first/last name (Open edX convention) but a
        # name stored in the UserProfile model.
        self.user = UserFactory.create(
            first_name='',
            last_name='',
            profile__name='Jane Doe',
        )
        self.receiver_called = False

    def _event_receiver_side_effect(self, **kwargs):  # pylint: disable=unused-argument
        self.receiver_called = True

    def test_profile_name_used_when_django_name_fields_are_blank(self):
        """
        When a user has blank first_name and last_name but a name in UserProfile.name,
        the COURSE_PASSING_STATUS_UPDATED event must carry the profile name, not an
        empty string.

        Before the fix, user.get_full_name() returned '' and no fallback was applied,
        so the event's pii.name field was incorrectly empty.
        """
        event_receiver = mock.Mock(side_effect=self._event_receiver_side_effect)
        COURSE_PASSING_STATUS_UPDATED.connect(event_receiver)

        grade_factory = CourseGradeFactory()
        with mock_passing_grade():
            grade_factory.update(self.user, self.course)

        self.assertTrue(self.receiver_called)

        emitted_pii = event_receiver.call_args.kwargs['course_passing_status'].user.pii
        self.assertEqual(emitted_pii.name, 'Jane Doe')
        self.assertNotEqual(emitted_pii.name, '')


class CCXCoursePassingStatusProfileNameTest(SharedModuleStoreTestCase, OpenEdxEventsTestMixin):
    """
    Tests that CCX_COURSE_PASSING_STATUS_UPDATED emits the profile name for users who
    have blank first_name/last_name but a name stored in user.profile.name.
    """

    ENABLED_OPENEDX_EVENTS = [
        "org.openedx.learning.ccx.course.passing.status.updated.v1",
    ]

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.start_events_isolation()

    def setUp(self):
        super().setUp()
        self.course = CourseFactory.create()
        # Create a user with blank first/last name (Open edX convention) but a
        # name stored in the UserProfile model.
        self.user = UserFactory.create(
            first_name='',
            last_name='',
            profile__name='Mei Nakamura',
        )
        self.coach = AdminFactory.create()
        self.ccx = ccx = CustomCourseForEdX(
            course_id=self.course.id, display_name='Test CCX', coach=self.coach
        )
        ccx.save()
        self.ccx_locator = CCXLocator.from_course_locator(self.course.id, ccx.id)
        self.receiver_called = False

    def _event_receiver_side_effect(self, **kwargs):  # pylint: disable=unused-argument
        self.receiver_called = True

    def test_profile_name_used_when_django_name_fields_are_blank(self):
        """
        When a user has blank first_name and last_name but a name in UserProfile.name,
        the CCX_COURSE_PASSING_STATUS_UPDATED event must carry the profile name, not an
        empty string.

        Before the fix, user.get_full_name() returned '' and no fallback was applied,
        so the event's pii.name field was incorrectly empty.
        """
        event_receiver = mock.Mock(side_effect=self._event_receiver_side_effect)
        CCX_COURSE_PASSING_STATUS_UPDATED.connect(event_receiver)

        grade_factory = CourseGradeFactory()
        with mock_passing_grade():
            grade_factory.update(self.user, self.store.get_course(self.ccx_locator))

        self.assertTrue(self.receiver_called)

        emitted_pii = event_receiver.call_args.kwargs['course_passing_status'].user.pii
        self.assertEqual(emitted_pii.name, 'Mei Nakamura')
        self.assertNotEqual(emitted_pii.name, '')
