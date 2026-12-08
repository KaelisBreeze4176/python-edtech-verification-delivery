"""Resend a learner's verification code and report its delivery state."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """An API envelope with ok=false."""

    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class LearnerVerification:
    learner_id: str
    course_id: str
    verification_message_id: str
    deadline: datetime


@dataclass(frozen=True)
class DeliveryReport:
    learner_id: str
    course_id: str
    message_id: str
    state: str
    educator_note: str


class InfraiSmsClient:
    """Small REST client that keeps the API envelope visible at the call site."""

    # The copied capability idiom is sms.resend; the concrete REST call is below.

    def __init__(self, key: str, opener: Callable[..., Any] = urlopen):
        self.key = key
        self.opener = opener

    def _request(self, method: str, path: str) -> dict[str, Any]:
        request = Request(
            f"https://api.infrai.cc{path}",
            method=method,
            headers={"Authorization": f"Bearer {self.key}", "Accept": "application/json"},
        )
        for attempt in range(3):
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
                    if not envelope.get("ok"):
                        error = envelope.get("error", {})
                        raise InfraiError(error.get("code", "API_ERROR"), error, status)
                    if status >= 500:
                        raise InfraiError("SERVER_RESPONSE", envelope, status)
                    return envelope
            except HTTPError as error:
                if error.code == 429 and attempt < 2:
                    retry_after = error.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                if error.code >= 500 and attempt < 2:
                    time.sleep(2**attempt)
                    continue
                raise
            except URLError:
                if attempt == 2:
                    raise
                time.sleep(2**attempt)
        raise RuntimeError("request retry budget exhausted")

    def resend(self, message_id: str) -> dict[str, Any]:
        return self._request("POST", f"/v1/sms/resend/{message_id}")

    def events(self, message_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/sms/events/{message_id}")


def should_resend(verification: LearnerVerification, now: datetime) -> bool:
    """A stuck code is resent only while the learner can still finish the course."""
    return now < verification.deadline


def resend_verification(
    verification: LearnerVerification,
    client: InfraiSmsClient,
    now: datetime,
) -> DeliveryReport:
    if not should_resend(verification, now):
        return DeliveryReport(
            verification.learner_id,
            verification.course_id,
            verification.verification_message_id,
            "deadline_expired",
            "No resend: the learner deadline has passed.",
        )
    resent = client.resend(verification.verification_message_id)
    message_id = resent["data"]["message_id"]
    events = client.events(message_id)
    state = events["data"].get("state", "queued")
    return DeliveryReport(
        verification.learner_id,
        verification.course_id,
        message_id,
        state,
        f"Verification delivery is {state} for educator review.",
    )


def client_from_environment() -> InfraiSmsClient:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise RuntimeError("INFRAI_API_KEY is required")
    return InfraiSmsClient(key)
