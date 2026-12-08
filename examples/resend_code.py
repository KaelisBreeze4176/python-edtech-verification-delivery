import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.verification_delivery import LearnerVerification, client_from_environment, resend_verification


def main() -> None:
    parser = argparse.ArgumentParser(description="Resend a learner verification SMS")
    parser.add_argument("--message-id", required=True, help="the existing verification message ID to resend")
    args = parser.parse_args()
    learner = LearnerVerification(
        learner_id="learner-104",
        course_id="course-algebra-1",
        verification_message_id=args.message_id,
        deadline=datetime(2030, 6, 30, 23, 59, tzinfo=timezone.utc),
    )
    report = resend_verification(learner, client_from_environment(), datetime.now(timezone.utc))
    print(report)


if __name__ == "__main__":
    main()
