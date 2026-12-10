"""EMAIL_LANGUAGES: only readers in the listed email languages get the
automated emails (emails/sending.py ``language_open``)."""

from __future__ import annotations

from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from library.admin_views.status import sending_state

from . import broadcasts, lifecycle, plan_reminders
from . import weekly_recap as recap
from .automations import _send as send_automation_email
from .models import AutomationRun, EmailMessage, EmailSubscription
from .sending import language_open
from .sweeps import eligible_subscription
from .tests import SENDING, _broadcast, _make_profile
from .tests_automations import _flow
from .tests_weekly_recap import NOW, SUNDAY, _read_on, _reader

ENGLISH_ONLY = override_settings(EMAIL_LANGUAGES={"en"})


def _subscription(profile) -> EmailSubscription:
    return EmailSubscription.objects.get_or_create(profile=profile)[0]


class LanguageOpenTests(TestCase):
    def test_english_only_when_unset(self):
        english = _make_profile(locale="en", email="en@example.com")
        swahili = _make_profile(locale="sw", email="sw@example.com")
        with override_settings(EMAIL_LANGUAGES=set()):
            self.assertTrue(language_open(_subscription(english)))
            self.assertFalse(language_open(_subscription(swahili)))
            self.assertEqual(sending_state()["languages"], ["en"])

    def test_a_star_opens_every_language(self):
        reader = _make_profile(locale="sw")
        with override_settings(EMAIL_LANGUAGES={"*"}):
            self.assertTrue(language_open(_subscription(reader)))
            self.assertTrue(
                EmailSubscription.objects.filter(
                    EmailSubscription.wants_stream_q("announcements")
                ).exists()
            )
            self.assertEqual(sending_state()["languages"], [])

    @ENGLISH_ONLY
    def test_only_the_listed_email_languages(self):
        english = _make_profile(locale="en", email="en@example.com")
        spanish = _make_profile(locale="es", email="es@example.com")
        self.assertTrue(language_open(_subscription(english)))
        self.assertFalse(language_open(_subscription(spanish)))

    @ENGLISH_ONLY
    def test_the_email_language_choice_wins_over_the_reading_language(self):
        reader = _make_profile(locale="es")
        subscription = _subscription(reader)
        subscription.email_locale = "en"
        subscription.save()
        self.assertTrue(language_open(subscription))

    @override_settings(EMAIL_LANGUAGES={"pt-BR"})
    def test_a_regional_code_opens_its_language(self):
        reader = _make_profile(locale="pt")
        self.assertTrue(language_open(_subscription(reader)))

    @ENGLISH_ONLY
    def test_wants_stream_and_its_mirror_agree(self):
        """Every automated sender asks ``wants_stream``; its ORM mirror must
        pick out the same readers (the recap's candidates, admin counts)."""
        readers = {
            "en": _make_profile(locale="en", email="1@example.com"),
            "en-GB": _make_profile(locale="en-GB", email="2@example.com"),
            "blank": _make_profile(locale="", email="3@example.com"),
            "es": _make_profile(locale="es", email="4@example.com"),
            "es, email in en": _make_profile(locale="es", email="5@example.com"),
            "en, email in es": _make_profile(locale="en", email="6@example.com"),
        }
        for reader in readers.values():
            _subscription(reader)
        EmailSubscription.objects.filter(profile=readers["es, email in en"]).update(
            email_locale="en"
        )
        EmailSubscription.objects.filter(profile=readers["en, email in es"]).update(
            email_locale="es"
        )
        wanted = {
            name
            for name, reader in readers.items()
            if EmailSubscription.objects.get(profile=reader).wants_stream(
                "announcements"
            )
        }
        self.assertEqual(wanted, {"en", "en-GB", "blank", "es, email in en"})
        mirrored = set(
            EmailSubscription.objects.filter(
                EmailSubscription.wants_stream_q("announcements")
            ).values_list("profile_id", flat=True)
        )
        self.assertEqual(mirrored, {readers[name].pk for name in wanted})

    @ENGLISH_ONLY
    def test_the_status_page_names_them(self):
        self.assertEqual(sending_state()["languages"], ["en"])


@SENDING
@ENGLISH_ONLY
@mock.patch("emails.sending.send_email", return_value="rid-lang")
class SendersTests(TestCase):
    """Each automated sender passes over a reader whose language isn't listed,
    and records nothing for them."""

    def setUp(self):
        self.english = _make_profile(locale="en", email="en@example.com")
        self.spanish = _make_profile(locale="es", email="es@example.com")

    def assertNothingFor(self, profile):
        self.assertFalse(EmailMessage.objects.filter(recipient=profile).exists())

    def test_the_welcome(self, send):
        self.assertIsNone(lifecycle.send_welcome(self.spanish))
        self.assertIsNone(lifecycle.send_due(self.spanish))
        self.assertNothingFor(self.spanish)
        self.assertIsNotNone(lifecycle.send_welcome(self.english))

    def test_the_event_sweeps(self, send):
        # Getting started, milestones and series nudges share this front gate.
        self.assertIsNone(eligible_subscription(self.spanish, "getting_started"))
        self.assertIsNotNone(eligible_subscription(self.english, "getting_started"))

    def test_plan_reminders(self, send):
        with mock.patch.object(
            plan_reminders, "due_plan_email", return_value=None
        ) as due:
            plan_reminders.send_due(self.spanish)
            due.assert_not_called()
            plan_reminders.send_due(self.english)
            due.assert_called_once()

    def test_the_weekly_recap(self, send):
        english = _reader(locale="en", email="recap-en@example.com")
        spanish = _reader(locale="es", email="recap-es@example.com")
        _read_on(english, SUNDAY)
        _read_on(spanish, SUNDAY)
        self.assertIsNone(recap.send_due(spanish, NOW))
        self.assertNothingFor(spanish)
        self.assertIsNotNone(recap.send_due(english, NOW))

    def test_automations(self, send):
        automation, email = _flow(
            {"type": "signed_up"},
            lambda e: [{"id": "e", "type": "email", "email": e.pk}],
        )
        run = AutomationRun.objects.create(
            automation=automation, profile=self.spanish, next_at=timezone.now()
        )
        self.assertEqual(
            send_automation_email(run, email, timezone.now(), {}), "skipped"
        )
        self.assertNothingFor(self.spanish)

    def test_broadcasts(self, send):
        broadcast = _broadcast()
        self.assertEqual(
            broadcasts._send_one(broadcast, self.spanish, _subscription(self.spanish)),
            "skipped",
        )
        self.assertNothingFor(self.spanish)
        broadcasts._send_one(broadcast, self.english, _subscription(self.english))
        self.assertTrue(EmailMessage.objects.filter(recipient=self.english).exists())

    def test_a_test_send_goes_regardless(self, send):
        spanish = _reader(locale="es", email="admin-es@example.com")
        message = recap.send_test(spanish)
        self.assertIsNotNone(message)
        self.assertTrue(message.is_test)


class NoCostWhenAllOpenTests(TestCase):
    @override_settings(EMAIL_LANGUAGES={"*"})
    def test_wants_stream_reads_no_profile_when_every_language_is_open(self):
        reader = _make_profile()
        _subscription(reader)
        subscription = EmailSubscription.objects.get(profile=reader)
        with self.assertNumQueries(0):
            subscription.wants_stream("announcements")
