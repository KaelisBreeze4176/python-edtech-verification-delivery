from datetime import datetime, timezone

from src.verification_delivery import DeliveryReport, LearnerVerification, resend_verification


class FakeClient:
    def resend(self, message_id):
        assert message_id == "stuck-message"
        return {"ok": True, "data": {"message_id": "resent-message"}}

    def events(self, message_id):
        assert message_id == "resent-message"
        return {"ok": True, "data": {"state": "delivered"}}


def test_resend_reports_delivery_for_an_open_course_deadline():
    verification = LearnerVerification(
        "learner-7", "course-3", "stuck-message", datetime(2030, 1, 2, tzinfo=timezone.utc)
    )
    report = resend_verification(
        verification, FakeClient(), datetime(2030, 1, 1, tzinfo=timezone.utc)
    )
    assert report == DeliveryReport(
        "learner-7", "course-3", "resent-message", "delivered",
        "Verification delivery is delivered for educator review.",
    )
