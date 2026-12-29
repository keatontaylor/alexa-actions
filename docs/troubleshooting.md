# Troubleshooting and safe updates

## Find which stage fails

1. For new skills and [existing hosted skills](alexa-setup.md#migrate-an-existing-alexa-hosted-skill), use a self-managed Lambda. Check the complete configured ZIP, matching runtime/architecture, handler `lambda_function.lambda_handler`, Skill ID verification and endpoint ARN. Check regional overrides if only some requests reach the new function. See [deployment/tests](testing.md).
2. Import and build the entire [interaction model for your locale](locales.md). Confirm development testing is enabled and the selected endpoint is deployed. In the simulator, say `open <your invocation name>` and inspect Skill I/O. Check that the application ID corresponds to your skill in both request context/session; compare it locally rather than posting the full envelope. Amazon describes [custom skill invocation](https://developer.amazon.com/en-US/docs/alexa/custom-skills/understanding-how-users-invoke-custom-skills.html).
3. Check the backend request/response summary. It logs request type, intent, locale, request ID, supported interface names, end-session flag and local completion state. HA calls log method/path/status. It does not log tokens, full request envelopes, recognized person/device IDs or helper content at normal log level. A 401 means authentication, a 404 on the helper URL means helper/base URL, and transport/invalid-state errors require fixing connectivity or helper JSON first. Read-only access from the Lambda to the helper must work before answers can post events.
4. Check the HA script trace and helper value. Use the correct [UI/file wrapper](home-assistant.md), keep the JSON within 255 characters and verify the launch integration/action. Watch `alexa_actionable_notification` in HA Developer Tools > Events. Responses are events; the question helper is not a response-history store. Managed mode additionally emits its [filtered result event](managed-notifications.md).
5. If the expected intent reaches Lambda and an event POST succeeds, check the automation's direct `event_data` filter. If the wrong intent/skill is reached, use Amazon's utterance profiler and simulator before changing response handlers. If only a physical device fails, record its model/generation, locale, launch method, actual request interfaces and whether an end callback arrives.

“You have no new notifications at this time” is not a prompt in this project's backend. That alone does not identify its source. For #275, establish whether this skill's LaunchRequest/application ID reached the selected endpoint before treating it as a helper or SDK error.

## Legacy Alexa-hosted dependency failures

[Issue #286](https://github.com/keatontaylor/alexa-actions/issues/286) reports a deployment failure that disappeared after changing urllib3. [Discussion #274](https://github.com/keatontaylor/alexa-actions/discussions/274) separately reports Python 3.8 and OpenSSL 1.0.2k on a hosted skill. `urllib3>=2.6,<3` cannot install on Python 3.8, and earlier v2 releases that support Python 3.8 still require OpenSSL 1.1.1 or later to import. Use the complete updated `lambda/requirements.txt`, which selects `urllib3>=1.26.20,<2` below Python 3.10. Do not use an unbounded `urllib3>=1.26.20`; it can resolve to v2. Restore your private settings, then save and deploy the development backend.

The HTML/OAuth redirect shown in #286 alone does not identify a backend exception. If deployment still fails, establish whether it fails before the Code tab exists, while pip installs requirements, or when Lambda imports the handler; record the dependency error and hosting/runtime details. The legacy urllib3 branch is [unmaintained](https://urllib3.readthedocs.io/en/stable/v2-migration-guide.html). Use the self-managed Python 3.13 route for maintained urllib3; the hosted compatibility constraint does not upgrade Amazon's Python/OpenSSL.

## Alexa+ and launch methods

[Discussion #274](https://github.com/keatontaylor/alexa-actions/discussions/274) includes an October 2026 report from an en-AU Echo Dot: a spoken launch reached `LaunchRequest`, then `AMAZON.YesIntent`, and posted the HA event. An HA `alexa_devices.send_text_command` launch played the question with `shouldEndSession: false`, but the spoken Yes never reached the skill; Alexa+ responded independently and sent a delayed `SessionEndedRequest` roughly four minutes later. Both launches reported the same locale and interface list. This is evidence of a launch/routing difference on that tested setup, not proof that all Alexa+ devices or launch integrations behave alike. The repository has no verified fix for that routing behavior.

Compare these paths with the same helper question and device:

1. Say `open <invocation name>` aloud and answer Yes. Confirm LaunchRequest, YesIntent and a successful HA event POST in the safe summary logs.
2. Launch through your configured HA integration and answer Yes. Check whether any IntentRequest arrives after the question; a successful helper GET alone does not prove the answer can reach the skill.
3. If Alexa answers with its own notification message, try a distinct invocation name without `notifications`, save/build the model and update the HA launch name to match. Interception of names containing `notifications` is also reported in #274; this is a troubleshooting experiment, not a guaranteed fix.

If only the HA launch loses the answer, use the spoken launch or a device/launch method you have verified. The backend cannot post a Yes/No response it never receives. [HA-managed deadlines](managed-notifications.md) can resolve the automation with `ResponseNone` without waiting for Amazon's delayed callback, but cannot restore microphone routing. Include device generation, locale, Alexa+ status, integration/action, request types, `shouldEndSession` and HA status codes when reporting results; keep tokens and full request envelopes private.

## Logs and personalization

For self-managed Lambda, the execution role needs CloudWatch log-writing permissions; the signed-in viewer also needs permission to read the log group. An IAM permission error opening logs is not proof the Italian model failed. Use the [AWS logging guide](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-cloudwatchlogs.html) and the hosted console's own code/log controls for Alexa-hosted skills. Do not apply self-managed runtime/IAM instructions to a hosted service you cannot administer.

`event_person_id` appears only when Amazon recognizes and provides a person. Enable the skill's personalization/permissions and test consenting profiles with the simulator, following [Amazon personalization guidance](https://developer.amazon.com/en-US/docs/alexa/custom-skills/add-personalization-to-your-skill.html). Missing identity is supported and does not prevent Yes/No events. The skill receives structured intents/slots, not microphone audio, so it cannot filter TV noise or guarantee recognition. See [response metadata](response-handling.md).

## Fire TV Cube and screen devices

**TV power and the skill screen.** In [#276](https://github.com/keatontaylor/alexa-actions/issues/276), a third-generation Cube running v0.13.0 left an off TV asleep. With the TV already on, the skill screen appeared until the user answered or about 30 seconds passed. Spoken replies reached HA. The launch response sends no card or display directive. There is no verified way to hide that screen while keeping the question active on the Cube.

If the TV wakes, compare a spoken launch with your HA launch while the TV is off. Report the Cube generation, locale, launch action and which path woke the TV. Use an audio Echo to avoid the screen. For [multi-device or presence routing](managed-notifications.md) on the development branch, set `audio_only: true`, mark screen targets `screen: true` and provide an audio target.

**Playback interruption.** A [Cube owner reported](https://github.com/keatontaylor/alexa-actions/issues/276#issuecomment-7898417820) that the skill interrupted a stream and returned to the Home screen afterward. If your HA media player reliably reports `playing`, you can route the question to a nearby Echo during playback. A managed deadline cannot resume the stream.

**Delayed silence events.** The screen disappearing does not tell Lambda that the question timed out. A [v0.13.0 tester](https://github.com/keatontaylor/alexa-actions/issues/276#issuecomment-7897766986) saw delayed `ResponseNone` on a Cube and an Echo using Alexa+ with both launch integrations. In the [CloudWatch excerpt](https://github.com/keatontaylor/alexa-actions/issues/276#issuecomment-7897962601), all four `SessionEndedRequest` entries fell within 10–30 ms of a launch. Each HA POST succeeded within 395 ms of the end request. The logs lack session IDs, so they cannot establish the exact delay for each question. Classic Alexa was not tested.

On this branch the session log also shows the [end reason](https://developer.amazon.com/en-US/docs/alexa/custom-skills/request-types-reference.html). For a pending question, `EXCEEDED_MAX_REPROMPTS` and `USER_INITIATED` cause a raw `ResponseNone` POST. An `ERROR` callback or a new launch alone does not. The published v0.13.0 logs show the request type without the reason.

For a predictable HA deadline, use the [v0.13.0 managed package](https://github.com/keatontaylor/alexa-actions/blob/v0.13.0/docs/managed-notifications.md) or [matching development package](managed-notifications.md). Call `script.activate_alexa_actionable_notification_managed` with `timeout_seconds` and move the automation's trigger to **`alexa_actionable_notification_managed`**. This produces a managed result even if Alexa's callback is late or missing. Listening to both raw and managed events for the same action risks running it twice.

## Update and rollback

Back up your deployed backend, settings (`HOME_ASSISTANT_URL`, `VERIFY_SSL`, `TOKEN`, `DEBUG`, optional device metadata), exported interaction models and HA scripts/automations before updating. Keep credentials out of commits and issue comments. Apply the PRs in their stated dependency order; development artifacts are proposals, not published releases.

For a [hosting migration](alexa-setup.md#migrate-an-existing-alexa-hosted-skill), keep the existing models and HA scripts. For a version upgrade, restore your settings in the matching Lambda package and test launch, answer and error paths. If the release changes the model, merge custom selections and utterances into the matching locale file before rebuilding. Update HA scripts with the proper wrapper and reload them. Adding managed helpers requires a restart and moving side-effect consumers to the managed event.

Keep the previous source/artifact/models/HA configuration for rollback. Restore those together if necessary. When using a Lambda published version/alias, retain the prior version and use the test alias/endpoint flow you already manage. Do not publish a production skill or promote hosted development changes until their own simulator/live checks pass.

For Node-RED use the [local launch example](node-red.md) and [official setup documentation](https://nodered.org/docs/getting-started/), rather than relying on an unavailable third-party tutorial. Official Alexa/HA/AWS documentation checked 2026-09-26. Physical-device behaviors and Amazon server-side builds remain to be confirmed by testers.
