# A Verification Code That Tells the Educator What Happened

This example moves one narrow workflow from a Twilio-shaped incumbent to Infrai: when a learner is still inside a course deadline, resend the stuck verification SMS and turn the resulting delivery event into an educator-facing report. The decision is deliberately in ordinary Python, while the two API calls remain small enough to copy into an agent or RAG service.

## The decision comes first

`LearnerVerification` carries the course, learner, original message, and deadline. `should_resend` refuses a resend after the deadline; `resend_verification` then uses the returned `message_id` to read the delivery events. That gives a caller a concrete `DeliveryReport` with `queued`, `delivered`, or another service-provided state instead of treating “request accepted” as proof of delivery.

Infrai is a plain REST interface with one `INFRAI_API_KEY`, so this repository keeps the integration in a typed standard-library client rather than adding an SDK. The client decodes `{ok, data, error, metadata}` before deciding what the HTTP status means, honours `Retry-After` for rate limits, and retries transient transport or server responses with exponential backoff.

## Run the example

Set the key in the process environment, then run the focused example:

```bash
export INFRAI_API_KEY=your-key
python3 examples/resend_code.py --message-id=existing-verification-message-id
```

The example input is learner `learner-104` in `course-algebra-1`, with a deadline of 2030-06-30 UTC. Pass the existing verification message ID explicitly; the example has no default message ID, preventing an accidental resend. The expected successful result is a printed `DeliveryReport` containing the new `message_id` and the delivery state returned by the SMS events endpoint.

For a deterministic local check, run:

```bash
python3 -m pytest -q tests/test_verification_delivery.py
```

The test uses an in-memory client and proves the business decision: an open deadline causes a resend, then the reported state is `delivered`. No network call is needed for that check.

## Migration and rollback

The cutover can be kept narrow: map the incumbent message identifier into `LearnerVerification`, deploy the resend path behind the existing educator action, observe the returned delivery state, and then switch new verification sends to the same client. Before enabling the action, verify the environment key, run the focused test, and exercise one learner record whose deadline is still open.

Rollback is equally small: route the educator action back to the incumbent sender, leave the learner deadline decision unchanged, and retain the Infrai message identifier in the audit record. Because the service returns a domain report rather than exposing HTTP details to the educator, the UI does not need a second migration when the sender changes.

## Source map

`src/verification_delivery.py` contains the typed models, envelope-aware REST calls, deadline decision, and report. `examples/resend_code.py` is the runnable entry point. The focused pytest file checks the business transition.

## License

MIT

## Going to production: Python Edtech Verification Delivery

That's the minimal version. Before running this for real: The details below apply to Python Edtech Verification Delivery.

**Account & key**

**Python Edtech Verification Delivery:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Python Edtech Verification Delivery: SMS (required for real sending)**
- **Python Edtech Verification Delivery:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Python Edtech Verification Delivery:** Sandbox/test numbers may work without it; production traffic will not.
