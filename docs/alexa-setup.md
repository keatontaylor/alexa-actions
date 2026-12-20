# Set up Alexa Actions on AWS Lambda

[Amazon ended new Alexa-hosted skill creation](https://developer.amazon.com/en-US/docs/alexa/ask-overviews/deprecated-features.html) on December 8, 2026. Amazon asks developers to migrate existing hosted skills **by March 2027**. This guide uses a Custom skill and an AWS Lambda function in your own AWS account. AWS usage charges may apply.

Choose **one** starting point, then continue with [the Lambda setup](#create-the-lambda-function).

## Migrate an existing Alexa-hosted skill

**Keep your existing skill.** Changing its endpoint preserves its Skill ID, invocation name and interaction models. With those unchanged, you can keep your working Home Assistant (HA) scripts, helper and automations. Skip the new-skill and model import steps.

1. In the [Alexa developer console](https://developer.amazon.com/alexa/console/ask), use **Copy Skill ID** under your existing skill. Open its development version. Record the default and any regional endpoints under **Build > Endpoint**.
2. Select **Code > Download Skill** before changing endpoints. Save the export privately. It includes the manifest, models and source, which may contain your HA token. Back up the live version separately if applicable. The export is for recovery and reference. Use the Lambda release ZIP below for deployment.
3. Note your HA settings and any custom code. If your modifications use hosted S3 or DynamoDB, move those resources to your own account and update the code and permissions before switching endpoints. The standard Alexa Actions backend uses HA for state.
4. [Create the Lambda function](#create-the-lambda-function) and test with the same skill. Make any future backend deployments through AWS. The Alexa-hosted editor cannot deploy to your new function.

See Amazon's [conversion and download instructions](https://developer.amazon.com/en-US/docs/alexa/hosted-skills/alexa-hosted-skills-create.html) and the [v0.13.0 migration report](https://github.com/keatontaylor/alexa-actions/issues/295).

## Create a new Custom skill

1. In the [Alexa developer console](https://developer.amazon.com/alexa/console/ask), select **Create Skill**. Enter a name and choose the locale of your device or simulator.
2. Choose **Other** if no experience fits, **Custom** for the model and **Provision your own backend resources** for hosting. Choose a starter template, review and create the skill. Copy the **Skill ID** from the skill list. See [Amazon's creation guide](https://developer.amazon.com/en-US/docs/alexa/devconsole/create-a-skill-and-choose-the-interaction-model.html).
3. Under **Build > Interaction Model > JSON Editor**, select the locale and import the complete [v0.13.0 model for that locale](https://github.com/keatontaylor/alexa-actions/tree/v0.13.0/skill-package/interactionModels/custom). Check the invocation name, save and **Build Model**. Repeat for each locale. For a development build use the [matching models](../skill-package/interactionModels/custom) and check [locale support](locales.md).
4. Install the [v0.13.0 HA helper and script](https://github.com/keatontaylor/alexa-actions/blob/v0.13.0/docs/home-assistant.md) or the [matching development examples](home-assistant.md). Alexa Media Player uses your Skill ID. Alexa Devices uses the invocation name and HA device ID.

## Create the Lambda function

1. In the [AWS Lambda console](https://console.aws.amazon.com/lambda/), select an [Alexa-supported region for your locale](https://developer.amazon.com/en-US/docs/alexa/custom-skills/host-a-custom-skill-as-an-aws-lambda-function.html). Examples include N. Virginia (`us-east-1`) for en-US, Ireland (`eu-west-1`) for en-GB and en-IN, and Oregon (`us-west-2`) for en-AU.
2. Choose **Create function > Author from scratch**. Give it a name, select **Python 3.13** and **x86_64**, and create a basic execution role with CloudWatch logging permissions. Create the function.
3. Under **Configuration > General configuration**, allow enough [execution time](https://docs.aws.amazon.com/lambda/latest/dg/configuration-timeout.html) for startup and the HA call. Eight seconds is a reasonable starting point. Alexa still needs a [response within about eight seconds](https://developer.amazon.com/en-US/docs/alexa/custom-skills/send-the-user-a-progressive-response.html).

## Configure and upload the ZIP

Download **AlexaActionsWithBinaryLinux.zip** from the [v0.13.0 release assets](https://github.com/keatontaylor/alexa-actions/releases/tag/v0.13.0) for Python 3.13 on x86_64. **AlexaActionsNoBinaryLinux.zip** is the pure Python alternative. Both include the ASK SDK and dependencies. GitHub's source archives lack those installed dependencies.

1. Extract the release ZIP to a private folder outside your repository. In **v0.13.0**, edit the constants at the top of `lambda_function.py`. This release ignores Lambda environment variables and `settings.json` for these settings.
   - Set `HOME_ASSISTANT_URL` to the HA HTTPS base URL reachable from Lambda, without `/api` or a helper path. Keep `VERIFY_SSL = True` with a valid certificate. A LAN-only URL requires [private connectivity](#private-home-assistant-through-tailscale).
   - Restore your existing `TOKEN` or create a [long-lived access token](https://www.home-assistant.io/docs/authentication/) under your HA profile's **Security** tab. Leave `TOKEN` empty if using working account linking. Preserve any optional settings you use.
2. ZIP **the contents** of the extracted folder. Open the result and check that `lambda_function.py`, `language_strings.json` and `ask_sdk_core/` appear at the root alongside the other files. Keep the configured ZIP private and restrict access to the function code. Anyone who can read it can read an embedded token.
3. In Lambda, choose **Code > Upload from > .zip file**, upload the complete configured ZIP and save. Under **Runtime settings**, verify the handler is `lambda_function.lambda_handler`. See [AWS Python ZIP deployment](https://docs.aws.amazon.com/lambda/latest/dg/python-package.html).

**Development builds only.** Packages containing [configuration.py](../lambda/configuration.py) also accept Lambda environment variables named `HOME_ASSISTANT_URL`, `TOKEN` and `VERIFY_SSL`. Environment values override private `settings.json` values, which override the Python constants. The current branch also supports `HTTP_TIMEOUT` (default 3 seconds, range 1–7 per HA call) for distant HA installations. See [package testing](testing.md).

## Connect the skill and test

1. In Lambda choose **Add trigger > Alexa Skills Kit**. Enable **Skill ID verification**, paste the Skill ID you copied and choose **Add**. Copy the function ARN. See [Amazon's trigger instructions](https://developer.amazon.com/en-US/docs/alexa/custom-skills/host-a-custom-skill-as-an-aws-lambda-function.html).
2. In the same skill's **Build > Endpoint**, choose **AWS Lambda ARN** and paste the function ARN into **Default Region**. Clear any old hosted regional overrides or replace them with your own verified regional functions. Select **Save Endpoints**. The HA URL belongs in the backend configuration.
3. In HA, start listening for `alexa_actionable_notification` in **Developer Tools > Events**. Set `input_text.alexa_actionable_notification` to `{"text":"Did the test work?","event":"setup_test","suppress_confirmation":true}` when no question is pending.
4. In the Alexa console's **Test** tab, enable **Development**, choose the matching locale, enter `open <invocation name>` and answer Yes. Confirm the new Lambda's CloudWatch logs show a launch, helper GET, YesIntent and successful event POST. Expect `event_id: setup_test`, `event_response: ResponseYes` and `event_response_type: ResponseYes` in HA.
5. Test your normal HA launch with a harmless question on the intended device. If the simulator works but the device fails, check regional endpoints, the account and [launch method](troubleshooting.md#alexa-and-launch-methods). If you distribute a live skill, submit the tested changes for certification and republish to move live traffic. A private development skill can stay in development.

## Private Home Assistant through Tailscale

[MelleD's fork](https://github.com/MelleD/alexa-actions/tree/9e805dffe371656745a64ac2b3a6ba75d4d548ee) contributed a useful Lambda container and private-network walkthrough. Its guide is a reference for a separate deployment route, rather than instructions for the current upstream ZIP. This repository does not yet ship a Tailscale entrypoint, image-publishing workflow, or SOCKS-aware HTTP client.

The [HA Tailscale integration](https://www.home-assistant.io/integrations/tailscale/) only monitors tailnet devices. Install a real Tailscale client on the HA host, or arrange an appropriate subnet route. The Lambda also needs tailnet connectivity. [Tailscale's Lambda guide](https://tailscale.com/docs/install/cloud/aws/aws-lambda) uses userspace networking for this; the application must explicitly use the configured SOCKS/HTTP proxy. Merely setting `ALL_PROXY` on the current upstream `urllib3.PoolManager` does not enable SOCKS support.

For a container deployment, keep ECR and Lambda in the same region, use a matching single architecture, and keep image credentials private, following [AWS container requirements](https://docs.aws.amazon.com/lambda/latest/dg/images-create.html). Repository names and regions are deployment choices; `ha-custom-lambda-tailscale` and `eu-west-1` are values in the fork's workflow, not universal AWS requirements. [AWS OIDC roles](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html) can supply temporary CI credentials instead of copying long-lived AWS access keys into a guide.

Plan how new Lambda containers authenticate and how expired keys are replaced. Ephemeral device cleanup and auth-key expiry are different settings; [Tailscale auth-key documentation](https://tailscale.com/docs/features/access-control/auth-keys) also describes reusable keys and programmatic generation with OAuth. The fork's statement that automatic key creation is impossible should not be carried into a current guide.

Keep initialization and API requests within Alexa's approximately eight-second full-response window. Increasing the Lambda or HTTP timeout to ten seconds does not extend it, per [Amazon's response timing](https://developer.amazon.com/en-US/docs/alexa/custom-skills/send-the-user-a-progressive-response.html). A maintained Tailscale port needs bounded startup, current dependencies, correctly parsed settings, proxy timeouts/TLS behavior, and cold/warm-container tests before being offered as an upstream deployment option. The [fork review](fork-review-2026-09-26.md) records the remaining work.
