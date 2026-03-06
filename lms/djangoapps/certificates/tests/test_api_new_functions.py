"""
Tests for the new certificate API functions introduced to replace direct ORM model access.

These tests cover the functions added to lms/djangoapps/certificates/api.py to
encapsulate ORM operations behind API calls instead of direct model imports.
"""

from django.test import TestCase
from opaque_keys.edx.keys import CourseKey

from common.djangoapps.student.tests.factories import UserFactory
from lms.djangoapps.certificates.api import (
    create_generated_certificate,
    create_or_update_eligible_certificate_for_user,
    get_cert_history_for_course_id,
    get_cert_invalidations_for_course,
    get_certificate_generation_history,
    get_certificate_invalidation_entry,
    get_certificates_by_course_and_status,
    get_certificates_for_course_and_users,
    get_course_ids_from_certs_for_user,
    get_eligible_and_available_certificates,
    get_eligible_certificate,
    get_generated_certificate,
    get_unique_certificate_statuses,
    is_certificate_generation_enabled,
    set_certificate_generation_config,
)
from lms.djangoapps.certificates.data import CertificateStatuses
from lms.djangoapps.certificates.models import (
    CertificateGenerationConfiguration,
    CertificateGenerationHistory,
    CertificateInvalidation,
    GeneratedCertificate,
)
from lms.djangoapps.certificates.tests.factories import (
    CertificateInvalidationFactory,
    GeneratedCertificateFactory,
)
from lms.djangoapps.instructor_task.tests.factories import InstructorTaskFactory


class GetCourseIdsFromCertsForUserTests(TestCase):
    """Tests for get_course_ids_from_certs_for_user."""

    def setUp(self):
        super().setUp()
        self.user = UserFactory()
        self.course_key_1 = CourseKey.from_string("course-v1:org+course1+run1")
        self.course_key_2 = CourseKey.from_string("course-v1:org+course2+run1")
        GeneratedCertificate.objects.create(user=self.user, course_id=self.course_key_1)
        GeneratedCertificate.objects.create(user=self.user, course_id=self.course_key_2)

    def test_returns_course_ids_for_user_with_certs(self):
        """Returns all course IDs for which the user has certificates."""
        result = get_course_ids_from_certs_for_user(self.user.username)
        self.assertIn(self.course_key_1, result)
        self.assertIn(self.course_key_2, result)
        self.assertEqual(len(result), 2)

    def test_returns_empty_list_for_user_without_certs(self):
        """Returns an empty list for a user with no certificates."""
        other_user = UserFactory()
        result = get_course_ids_from_certs_for_user(other_user.username)
        self.assertEqual(result, [])

    def test_returns_empty_list_for_nonexistent_username(self):
        """Returns an empty list for a username that does not exist."""
        result = get_course_ids_from_certs_for_user("does_not_exist_username_xyz")
        self.assertEqual(result, [])


class GetGeneratedCertificateTests(TestCase):
    """Tests for get_generated_certificate."""

    def setUp(self):
        super().setUp()
        self.user = UserFactory()
        self.course_key = CourseKey.from_string("course-v1:org+course1+run1")

    def test_returns_data_object_when_cert_exists(self):
        """Returns a GeneratedCertificateData object when certificate exists."""
        GeneratedCertificate.objects.create(
            user=self.user,
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        result = get_generated_certificate(self.user, self.course_key)
        self.assertIsNotNone(result)
        self.assertEqual(result.user, self.user)
        self.assertEqual(result.course_id, self.course_key)

    def test_returns_none_when_cert_does_not_exist(self):
        """Returns None when no certificate exists for the user+course combination."""
        result = get_generated_certificate(self.user, self.course_key)
        self.assertIsNone(result)


class GetEligibleCertificateTests(TestCase):
    """Tests for get_eligible_certificate."""

    def setUp(self):
        super().setUp()
        self.user = UserFactory()
        self.course_key = CourseKey.from_string("course-v1:org+course1+run1")

    def test_returns_certificate_when_eligible_cert_exists(self):
        """Returns the eligible certificate when it exists for the user and course."""
        cert = GeneratedCertificateFactory(
            user=self.user,
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        result = get_eligible_certificate(self.user, self.course_key)
        self.assertIsNotNone(result)
        self.assertEqual(result.id, cert.id)

    def test_returns_none_when_no_eligible_cert(self):
        """Returns None when there is no eligible certificate for the user and course."""
        result = get_eligible_certificate(self.user, self.course_key)
        self.assertIsNone(result)


class GetEligibleAndAvailableCertificatesTests(TestCase):
    """Tests for get_eligible_and_available_certificates."""

    def setUp(self):
        super().setUp()
        self.user = UserFactory()
        self.course_key = CourseKey.from_string("course-v1:org+course1+run1")

    def test_returns_queryset_of_eligible_available_certs(self):
        """Returns a queryset containing eligible and available certificates for a user."""
        GeneratedCertificateFactory(
            user=self.user,
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        result = get_eligible_and_available_certificates(self.user)
        self.assertEqual(result.count(), 1)

    def test_returns_empty_queryset_for_user_without_certs(self):
        """Returns an empty queryset when user has no eligible/available certificates."""
        result = get_eligible_and_available_certificates(self.user)
        self.assertEqual(result.count(), 0)


class GetCertificatesByCourseAndStatusTests(TestCase):
    """Tests for get_certificates_by_course_and_status."""

    def setUp(self):
        super().setUp()
        self.user = UserFactory()
        self.course_key = CourseKey.from_string("course-v1:org+course1+run1")

    def test_returns_certificates_matching_course_and_status(self):
        """Returns certificates filtered by both course_id and status."""
        cert = GeneratedCertificateFactory(
            user=self.user,
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        result = get_certificates_by_course_and_status(
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first().id, cert.id)

    def test_returns_empty_when_status_does_not_match(self):
        """Returns empty queryset when no certificates match the given status."""
        GeneratedCertificateFactory(
            user=self.user,
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        result = get_certificates_by_course_and_status(
            course_id=self.course_key,
            status=CertificateStatuses.error,
        )
        self.assertEqual(result.count(), 0)


class GetCertificatesForCourseAndUsersTests(TestCase):
    """Tests for get_certificates_for_course_and_users."""

    def setUp(self):
        super().setUp()
        self.user1 = UserFactory()
        self.user2 = UserFactory()
        self.course_key = CourseKey.from_string("course-v1:org+course1+run1")

    def test_returns_certs_for_specified_users(self):
        """Returns only certificates for users in the given list."""
        GeneratedCertificate.objects.create(
            user=self.user1,
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        GeneratedCertificate.objects.create(
            user=self.user2,
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        result = get_certificates_for_course_and_users(
            course_id=self.course_key,
            users=[self.user1],
        )
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first().user, self.user1)

    def test_returns_empty_when_no_matching_users(self):
        """Returns empty queryset when no certificates exist for the given users."""
        other_user = UserFactory()
        result = get_certificates_for_course_and_users(
            course_id=self.course_key,
            users=[other_user],
        )
        self.assertEqual(result.count(), 0)


class GetUniqueStatusesTests(TestCase):
    """Tests for get_unique_certificate_statuses."""

    def setUp(self):
        super().setUp()
        self.user1 = UserFactory()
        self.user2 = UserFactory()
        self.course_key = CourseKey.from_string("course-v1:org+course1+run1")

    def test_returns_unique_statuses_for_course(self):
        """Returns the unique statuses present in the course certificates."""
        GeneratedCertificateFactory(
            user=self.user1,
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        GeneratedCertificateFactory(
            user=self.user2,
            course_id=self.course_key,
            status=CertificateStatuses.error,
        )
        result = get_unique_certificate_statuses(self.course_key)
        statuses = [entry["status"] for entry in result]
        self.assertIn(CertificateStatuses.downloadable, statuses)
        self.assertIn(CertificateStatuses.error, statuses)

    def test_returns_empty_for_course_with_no_certs(self):
        """Returns empty queryset for a course with no certificates."""
        empty_course = CourseKey.from_string("course-v1:org+emptycourse+run1")
        result = get_unique_certificate_statuses(empty_course)
        self.assertEqual(result.count(), 0)


class IsCertificateGenerationEnabledTests(TestCase):
    """Tests for is_certificate_generation_enabled."""

    def test_returns_false_by_default(self):
        """Certificate generation is disabled when no configuration exists."""
        result = is_certificate_generation_enabled()
        self.assertFalse(result)

    def test_returns_true_when_enabled(self):
        """Certificate generation is enabled after creating an enabled config record."""
        CertificateGenerationConfiguration.objects.create(enabled=True)
        result = is_certificate_generation_enabled()
        self.assertTrue(result)

    def test_returns_false_when_disabled(self):
        """Certificate generation is disabled after creating a disabled config record."""
        CertificateGenerationConfiguration.objects.create(enabled=True)
        CertificateGenerationConfiguration.objects.create(enabled=False)
        result = is_certificate_generation_enabled()
        self.assertFalse(result)


class SetCertificateGenerationConfigTests(TestCase):
    """Tests for set_certificate_generation_config."""

    def test_creates_enabled_config(self):
        """Creates a CertificateGenerationConfiguration record with enabled=True."""
        config = set_certificate_generation_config(enabled=True)
        self.assertTrue(config.enabled)
        self.assertIsNotNone(config.id)

    def test_creates_disabled_config(self):
        """Creates a CertificateGenerationConfiguration record with enabled=False."""
        config = set_certificate_generation_config(enabled=False)
        self.assertFalse(config.enabled)

    def test_default_enabled_is_true(self):
        """Default value for enabled is True."""
        config = set_certificate_generation_config()
        self.assertTrue(config.enabled)


class CreateGeneratedCertificateTests(TestCase):
    """Tests for create_generated_certificate."""

    def setUp(self):
        super().setUp()
        self.user = UserFactory()
        self.course_key = CourseKey.from_string("course-v1:org+course1+run1")

    def test_creates_certificate_with_required_fields(self):
        """Creates a GeneratedCertificate with the provided required fields."""
        cert = create_generated_certificate({
            "user": self.user,
            "course_id": self.course_key,
            "status": CertificateStatuses.downloadable,
        })
        self.assertIsNotNone(cert.id)
        self.assertEqual(cert.user, self.user)
        self.assertEqual(cert.course_id, self.course_key)

    def test_raises_value_error_when_missing_user(self):
        """Raises ValueError when user is not in cert_args."""
        with self.assertRaises(ValueError):
            create_generated_certificate({"course_id": self.course_key})

    def test_raises_value_error_when_missing_course_id(self):
        """Raises ValueError when course_id is not in cert_args."""
        with self.assertRaises(ValueError):
            create_generated_certificate({"user": self.user})


class CreateOrUpdateEligibleCertificateForUserTests(TestCase):
    """Tests for create_or_update_eligible_certificate_for_user."""

    def setUp(self):
        super().setUp()
        self.user = UserFactory()
        self.course_key = CourseKey.from_string("course-v1:org+course1+run1")

    def test_creates_new_certificate(self):
        """Creates a new GeneratedCertificate when none exists."""
        cert, created = create_or_update_eligible_certificate_for_user(
            user=self.user,
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        self.assertTrue(created)
        self.assertEqual(cert.user, self.user)
        self.assertEqual(cert.course_id, self.course_key)


class GetCertHistoryForCourseIdTests(TestCase):
    """Tests for get_cert_history_for_course_id."""

    def setUp(self):
        super().setUp()
        self.user = UserFactory()
        self.course_key = CourseKey.from_string("course-v1:org+course1+run1")

    def test_returns_history_for_course(self):
        """Returns all CertificateGenerationHistory records for the specified course."""
        task = InstructorTaskFactory.create(requester=self.user)
        CertificateGenerationHistory.objects.create(
            course_id=self.course_key,
            generated_by=self.user,
            instructor_task=task,
            is_regeneration=False,
        )
        result = get_cert_history_for_course_id(self.course_key)
        self.assertEqual(result.count(), 1)

    def test_returns_empty_for_unknown_course(self):
        """Returns empty queryset for a course with no generation history."""
        unknown_course = CourseKey.from_string("course-v1:org+unknown+run1")
        result = get_cert_history_for_course_id(unknown_course)
        self.assertEqual(result.count(), 0)


class GetCertificateGenerationHistoryTests(TestCase):
    """Tests for get_certificate_generation_history."""

    def setUp(self):
        super().setUp()
        self.user = UserFactory()
        self.course_key = CourseKey.from_string("course-v1:org+course1+run1")

    def test_returns_all_history_when_no_filters(self):
        """Returns all CertificateGenerationHistory records when no filters are given."""
        task = InstructorTaskFactory.create(requester=self.user)
        CertificateGenerationHistory.objects.create(
            course_id=self.course_key,
            generated_by=self.user,
            instructor_task=task,
            is_regeneration=False,
        )
        result = get_certificate_generation_history()
        self.assertGreaterEqual(result.count(), 1)

    def test_filters_by_course_id(self):
        """Returns only history records matching the given course_id."""
        task = InstructorTaskFactory.create(requester=self.user)
        CertificateGenerationHistory.objects.create(
            course_id=self.course_key,
            generated_by=self.user,
            instructor_task=task,
            is_regeneration=False,
        )
        result = get_certificate_generation_history(course_id=self.course_key)
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first().course_id, self.course_key)

    def test_filters_by_is_regeneration(self):
        """Returns only regeneration records when is_regeneration=True is given."""
        task = InstructorTaskFactory.create(requester=self.user)
        CertificateGenerationHistory.objects.create(
            course_id=self.course_key,
            generated_by=self.user,
            instructor_task=task,
            is_regeneration=True,
        )
        result = get_certificate_generation_history(is_regeneration=True)
        self.assertTrue(all(r.is_regeneration for r in result))


class GetCertInvalidationsForCourseTests(TestCase):
    """Tests for get_cert_invalidations_for_course."""

    def setUp(self):
        super().setUp()
        self.user = UserFactory()
        self.invalidated_by = UserFactory()
        self.course_key = CourseKey.from_string("course-v1:org+course1+run1")

    def test_returns_invalidations_for_course(self):
        """Returns all certificate invalidations for the given course."""
        cert = GeneratedCertificateFactory(
            user=self.user,
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        CertificateInvalidationFactory(
            generated_certificate=cert,
            invalidated_by=self.invalidated_by,
        )
        result = get_cert_invalidations_for_course(self.course_key)
        self.assertEqual(result.count(), 1)

    def test_returns_empty_for_course_with_no_invalidations(self):
        """Returns empty queryset for a course with no certificate invalidations."""
        empty_course = CourseKey.from_string("course-v1:org+emptycourse+run1")
        result = get_cert_invalidations_for_course(empty_course)
        self.assertEqual(result.count(), 0)


class GetCertificateInvalidationEntryOptionalFiltersTests(TestCase):
    """Tests for the optional filter parameters added to get_certificate_invalidation_entry."""

    def setUp(self):
        super().setUp()
        self.user = UserFactory()
        self.invalidated_by = UserFactory()
        self.course_key = CourseKey.from_string("course-v1:org+course1+run1")
        self.cert = GeneratedCertificateFactory(
            user=self.user,
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        self.invalidation = CertificateInvalidationFactory(
            generated_certificate=self.cert,
            invalidated_by=self.invalidated_by,
            notes="Test invalidation notes",
            active=True,
        )

    def test_returns_invalidation_entry_by_certificate(self):
        """Returns the invalidation entry matching the given certificate."""
        result = get_certificate_invalidation_entry(self.cert)
        self.assertIsNotNone(result)
        self.assertEqual(result.id, self.invalidation.id)

    def test_filters_by_invalidated_by(self):
        """Returns the invalidation entry when filtered by invalidated_by user."""
        result = get_certificate_invalidation_entry(
            self.cert, invalidated_by=self.invalidated_by
        )
        self.assertIsNotNone(result)
        self.assertEqual(result.id, self.invalidation.id)

    def test_returns_none_when_invalidated_by_does_not_match(self):
        """Returns None when the invalidated_by filter does not match any entry."""
        other_user = UserFactory()
        result = get_certificate_invalidation_entry(
            self.cert, invalidated_by=other_user
        )
        self.assertIsNone(result)

    def test_filters_by_active_status(self):
        """Returns the invalidation entry when filtered by active=True."""
        result = get_certificate_invalidation_entry(self.cert, active=True)
        self.assertIsNotNone(result)

    def test_returns_none_when_active_filter_does_not_match(self):
        """Returns None when active filter is False but invalidation is active."""
        result = get_certificate_invalidation_entry(self.cert, active=False)
        self.assertIsNone(result)

    def test_returns_none_when_no_invalidation_exists(self):
        """Returns None when no invalidation entry exists for the given certificate."""
        other_cert = GeneratedCertificateFactory(
            user=UserFactory(),
            course_id=self.course_key,
            status=CertificateStatuses.downloadable,
        )
        result = get_certificate_invalidation_entry(other_cert)
        self.assertIsNone(result)
