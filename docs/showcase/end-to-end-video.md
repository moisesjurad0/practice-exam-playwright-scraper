# End-to-end showcase: from a commit to a bot that learns (60 to 90 seconds)

A plan for one short video or GIF. **Nothing here was executed in any cloud.** It was written by
reading `infra/` and `packages/api/template.yaml` and by running the parts that run locally. Where a
claim is an expectation and not an observation, it says so.

The story, in one line: *a commit changes the infrastructure, HCP Terraform plans it, a person
approves, AWS resources exist, the bot runs there, attempt 1 scores 40 %, what it learned is stored
through the API in DynamoDB, attempt 2 scores 100 %, and everything is destroyed.*

## Can the chain work today?

**Not as one unattended chain, and none of it has run in the cloud.** Read in order, the pieces can
be made to work with the manual steps below. What was checked locally:

| Piece | Evidence |
| --- | --- |
| Bot + sample site in a real browser + Questions API: 40 % then 100 %, 14 records, 7 correct | `tests/e2e/test_the_bot_learns_the_sample_exam.py` (passes) |
| The bot server configured only by environment, started with `POST /run/1`, read back with `GET /run/1`, answers stored through the API | the local rehearsal described under "What was rehearsed locally" |
| The Dockerfile, the compose template, `main.tf` and the `.env` example agree on ports, file names and setting names | `tests/infra/test_host_wiring.py` |

What was **not** checked: the Docker image was never built, the host never booted, the workflows
never ran, HCP Terraform and AWS were never contacted, the API was never deployed.

## The chain, step by step

| # | Step | Made by | State |
| --- | --- | --- | --- |
| 1 | A commit (for example a new image tag in the workspace variables, or a change under `infra/`) opens a pull request | you | works by reading |
| 2 | `terraform-plan.yml` runs `terraform plan` against the HCP workspace (speculative plan) | GitHub Actions + HCP Terraform | needs the repository to be on GitHub with 4 settings (see prerequisites) |
| 3 | You run `terraform-apply.yml`, type `apply`, a reviewer approves the `production` environment, `terraform apply -auto-approve` runs remotely | GitHub Actions + HCP Terraform | needs reviewers on the environment: only on public repositories, or GitHub Pro or Team for private ones ([GitHub docs](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)) |
| 4 | Terraform creates the EC2 host, its security group and rules | HCP Terraform | works by reading; the example now uses `t3a.small` |
| 5 | **The API (DynamoDB, Lambda, API Gateway) is not created by this Terraform.** It is a SAM stack (`packages/api/template.yaml`), deployed by `deploy-api.yml` or `sam deploy` | you / GitHub Actions | **gap G1**: a second pipeline, outside HCP |
| 6 | First boot: cloud-init installs Docker and the Compose plugin, writes `docker-compose.yml` and `.env`, pulls the image, starts it | the host | needs the image to exist and be public (gap G3) |
| 7 | The container runs `exam-bot serve --serve-sample`; the sample site is served inside the container on 127.0.0.1 and Chromium drives it there | the container | the sample site needs nothing from the host; the image build is unverified |
| 8 | `POST /run/1` starts the exam; the bot learns over HTTP through `EXAM_BOT_API_URL` | you | **fixed**: the CLI now reads `EXAM_BOT_STORE` and `EXAM_BOT_API_URL` |
| 9 | `GET /run/1` shows 40 % then 100 % | you | **fixed**: the endpoint is new |
| 10 | `GET <api>/api/v1/questions/` shows 14 records; the DynamoDB console shows the same items | you | works by reading |
| 11 | Destroy the HCP workspace's resources and delete the SAM stack | you | no destroy workflow exists (gap G9) |

## Gaps that stop the full chain

### Fixed in this change (small, local, tested)

| What was wrong | Fix | Test |
| --- | --- | --- |
| Compose published `80:80` but the bot listens on 8080: the host would have answered nothing | `80:8080` | `tests/infra/test_host_wiring.py` |
| Nothing in the container could say where the API is: the CLI had no environment settings, and the example passed `QUIZ_API_ENDPOINT`, which nothing reads. The bot would have kept answers in memory and the API would have stayed empty | `EXAM_BOT_STORE` and `EXAM_BOT_API_URL` give `--store` and `--api-url` their defaults; the examples use them | `tests/e2e/test_the_bot_is_configured_by_environment.py`, `test_host_wiring.py` |
| No way to see the scores without logs (there is no shell on the host) | `GET /run/{exam}` returns status, one entry per attempt and `mastered` | `packages/bot/tests/test_bot_api.py` |
| `t3a.nano` (0.5 GiB) in the example, for a container that runs Chromium | example uses `t3a.small` (2 GiB); the default of the variable is unchanged. That 0.5 GiB is too small is an expectation, not a measurement | none (documentation) |

### Still open, with a size

Sizes: **S** is a setting, a file or a few lines. **M** is several resources or files, with tests or
a validation that needs a cloud account. **L** is a new subsystem or a design decision.

| # | Gap | Why it matters | Size |
| --- | --- | --- | --- |
| G1 | The API is deployed by SAM, not by Terraform. "HCP applies and AWS resources exist" is only true of the EC2 host | the video has two pipelines, or one is rewritten. Today: SAM runs as its own scene (`deploy-api.yml` through OIDC, or `sam deploy`) and `ApiUrl` is pasted into `container_env.EXAM_BOT_API_URL` in the workspace | **L** to move DynamoDB, Lambda and API Gateway into Terraform (an ADR, an artifact, tests); **S** to accept the manual hop |
| G2 | `EXAM_BOT_API_URL` has to be copied by hand from the SAM output into the HCP workspace | a person sits between two stacks | **S** manual; **M** to read it from a shared output |
| G3 | The image was never built. `packages/bot/Dockerfile` was written without a build; the publish workflow needs the repository on GitHub, the variable `DOCKER_IMAGE`, and the package must be public so the host can pull without logging in | the host would start with nothing to run. A failed build is possible | **S** if it builds, **M** if it does not |
| G4 | The repository is local only. Plan and apply run from GitHub Actions, which needs it published; `production` reviewers need a public repository or a paid plan | the "approve" scene | **S** (your decision to publish) |
| G5 | No SSM role on the instance. The variable text suggests Session Manager, but no instance profile is created, and SSH is closed | no shell for debugging; the video does not need one | **M** (an instance profile, a policy, a test of the plan) |
| G6 | The API has no authentication and a public URL while it exists | anyone who sees the URL can write to the table | **M** (an API key on API Gateway, the bot already sends `x-api-key`), or keep it up for minutes and never show the URL |
| G7 | First boot is slow and silent: `dnf update`, Docker, the Compose download and a large image pull. Nothing says when it is ready except `GET /ok` | the video needs a cut or a time-lapse. The duration was not measured | **S** (wait for `/ok`) |
| G8 | Playwright's Chromium runs as a non-root user inside the container. Playwright launches Chromium with its sandbox disabled by default, so it is expected to work, but nothing was run | the bot could fail at the first browser launch | verified only by running the image: **S** if it works |
| G9 | No destroy workflow, on purpose (apply is manual and gated; destroying is the same kind of act) | the destroy scene uses the HCP UI | **S** to add one with the same gate |
| G10 | The AWS provider needs the account's default VPC; some accounts have none | the plan fails | **S** (create one, or pass a subnet: **M**) |
| G11 | The workspace variables `allowed_http_cidrs` (a list) and `container_env` (a map) must be created as HCL variables; `allowed_http_cidrs` holds your own address | wrong type, or your IP on screen | **S** |

## Shot list

Total about 80 seconds. Captions are on-screen text in English. Record at 1280 x 720, a clean
browser profile, a clean terminal. The spoken track, if any, says nothing the caption does not.

| # | Time | On screen | Caption |
| --- | --- | --- | --- |
| 0 | 0:00 to 0:04 | Title card, no UI | **Commit → cloud → a bot that learns** |
| 1 | 0:04 to 0:12 | Editor: a one-line change; `git commit`, pull request opens | **1 · A commit changes the infrastructure** |
| 2 | 0:12 to 0:22 | Actions run "Terraform plan" turns green; HCP run page: "Plan finished", resources to add | **2 · HCP Terraform plans it. Nothing exists yet** |
| 3 | 0:22 to 0:32 | Actions "Terraform apply": type `apply`; the approval prompt; HCP run: Applying, then Applied | **3 · A person approves. Then it applies** |
| 4 | 0:32 to 0:40 | A terminal with the read-only profile: instance `running`, stack `CREATE_COMPLETE` (output cut to those fields) | **4 · The resources exist** |
| 5 | 0:40 to 0:46 | Time-lapse of the first boot; `curl "$HOST/ok"` returns `{"API_status":"OK"}` | **5 · The bot is up on the host** |
| 6 | 0:46 to 0:51 | `curl -X POST "$HOST/run/1"` returns `task queued..` | **6 · Start exam 1** |
| 7 | 0:51 to 1:02 | `curl "$HOST/run/1"` repeated until `finished`; the two attempts highlighted: 40 then 100 | **7 · Attempt 1: 40 %. It reads the feedback. Attempt 2: 100 %** |
| 8 | 1:02 to 1:09 | `curl "$API/api/v1/questions/"` piped to show `Count: 14`; the DynamoDB console with the items | **8 · What it learned is stored through the API in DynamoDB** |
| 9 | 1:09 to 1:16 | HCP: queue destroy plan, confirm, Applied; `sam delete` | **9 · Destroy everything** |
| 10 | 1:16 to 1:22 | The same read-only commands as shot 4: nothing left; HCP shows 0 resources | **10 · Nothing is left running** |

`$HOST` and `$API` are shell variables set off-camera, so the address never appears. For a GIF, use
shots 1, 3, 7, 8 and 10 only, and keep captions at 3 words per second at most.

## What must never be visible

| Never | Where it hides | What to do |
| --- | --- | --- |
| The AWS account id | the console's top-right menu, every ARN, role ARNs, the `AWS_DEPLOY_ROLE_ARN` variable, `Account` fields in CLI output, an S3 bucket or ECR path that contains it | crop the menu out; use `--query` to print only the fields you need; never open the variables page |
| Tokens and keys | the `TF_API_TOKEN` secret, an HCP API token, AWS access keys, GitHub tokens, the workspace environment variables page, the output of `env` | never open those pages on camera; sensitive variables show as hidden, still do not film them |
| IP addresses | the host's public IPv4, the API's invoke URL, your own address in `allowed_http_cidrs`, the plan output (it prints the security group rules) | use `$HOST` and `$API`; mark `allowed_http_cidrs` sensitive; blur the plan resource details |
| Email addresses and names | the GitHub and HCP user menus, commit authors in `git log`, the terminal prompt (user and machine names), window titles and paths, browser autofill | a clean profile, a neutral prompt (`PS1='$ '`), `git log --format=%s`, a fresh terminal window |
| Billing details | Cost Explorer, the billing page | not part of the story |
| The API while it is open | it has no authentication | keep it for minutes, never show its URL, delete it right after |

Go through the recording frame by frame, once, before it leaves your machine.

## What you must prepare (exact, manual)

None of this was done or checked. Each item is a decision or an action of yours.

1. **A sandbox AWS account** (not a production one), with a budget alert of a few dollars.
2. **An IAM user for HCP Terraform** with only what the host needs, and one access key, kept only as
   two **sensitive environment variables** in the HCP workspace (`AWS_ACCESS_KEY_ID`,
   `AWS_SECRET_ACCESS_KEY`). A starting policy, derived from the resources by reading and **not**
   tested against a real plan; tighten it with the first run's errors:

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": [
           "ec2:RunInstances", "ec2:TerminateInstances", "ec2:ModifyInstanceAttribute",
           "ec2:DescribeInstances", "ec2:DescribeInstanceAttribute", "ec2:DescribeInstanceTypes",
           "ec2:DescribeInstanceCreditSpecifications", "ec2:DescribeImages", "ec2:DescribeVolumes",
           "ec2:DescribeVpcs", "ec2:DescribeVpcAttribute", "ec2:DescribeSubnets",
           "ec2:DescribeNetworkInterfaces", "ec2:DescribeAccountAttributes", "ec2:DescribeTags",
           "ec2:CreateSecurityGroup", "ec2:DeleteSecurityGroup", "ec2:DescribeSecurityGroups",
           "ec2:DescribeSecurityGroupRules", "ec2:AuthorizeSecurityGroupIngress",
           "ec2:AuthorizeSecurityGroupEgress", "ec2:RevokeSecurityGroupIngress",
           "ec2:RevokeSecurityGroupEgress", "ec2:ModifySecurityGroupRules",
           "ec2:CreateTags", "ec2:DeleteTags"
         ],
         "Resource": "*",
         "Condition": { "StringEquals": { "aws:RequestedRegion": "us-east-1" } }
       },
       {
         "Effect": "Allow",
         "Action": "ssm:GetParameter",
         "Resource": "arn:aws:ssm:us-east-1::parameter/aws/service/ami-amazon-linux-latest/*"
       }
     ]
   }
   ```

   Prefer **dynamic provider credentials** (OIDC between HCP Terraform and AWS) if you can: nothing
   long-lived is stored. It needs an IAM identity provider and a role that trusts the workspace.
3. **An HCP Terraform organization and a workspace**, CLI-driven, remote execution, Terraform 1.5 or
   newer. Terraform variables: `image` (the image reference), `instance_type` = `t3a.small`,
   `allowed_http_cidrs` (HCL list, **sensitive**, your address as `/32`), `container_env` (HCL map
   with `EXAM_BOT_STORE = "http"` and `EXAM_BOT_API_URL`). A team or user API token for GitHub.
4. **The repository on GitHub** (your decision). Repository variables `TF_PLAN_ENABLED` = `true`,
   `TF_CLOUD_ORGANIZATION`, `TF_WORKSPACE`, `DOCKER_IMAGE` (`ghcr.io/<owner>/<name>`); secret
   `TF_API_TOKEN`; an environment named `production` with required reviewers (public repository, or
   GitHub Pro or Team). Run "Publish bot image" once and make the package public; public packages
   are free ([GitHub docs](https://docs.github.com/en/billing/concepts/product-billing/github-packages)).
5. **The API stack**: deploy `packages/api/template.yaml` (SAM) with the `deploy-api.yml` workflow
   (an OIDC role you create, repository variable `AWS_DEPLOY_ROLE_ARN`) or `sam build` and
   `sam deploy`. Copy the `ApiUrl` output, without the trailing slash, into
   `container_env.EXAM_BOT_API_URL`. A SAM deployer needs CloudFormation, Lambda, API Gateway,
   DynamoDB, S3 (artifact bucket), CloudWatch Logs and IAM role creation: a broad set, which is one
   more reason for a sandbox account.
6. **A read-only AWS profile** on your machine for shots 4 and 10, and a screen recorder.

## Cost of about one hour

Prices read on 2026-12-28 for us-east-1, USD. Arithmetic is mine; the prices are AWS's and
HashiCorp's.

| Item | Price | One hour |
| --- | --- | --- |
| EC2 `t3a.small`, Linux, On-Demand | $0.0188 per hour ([pricing feed behind the EC2 page](https://aws.amazon.com/ec2/pricing/on-demand/)) | $0.0188 |
| Public IPv4 address | $0.005 per hour ([VPC pricing](https://aws.amazon.com/vpc/pricing/)) | $0.0050 |
| EBS gp3, 8 GiB root volume | $0.08 per GB-month ([EBS pricing](https://aws.amazon.com/ebs/pricing/)): $0.64 per month | $0.0009 |
| API Gateway (REST), about 20 calls | $3.50 per million ([pricing](https://aws.amazon.com/api-gateway/pricing/)) | $0.0001 |
| Lambda, about 20 calls of 0.2 s at 256 MB | $0.20 per million requests, $0.0000166667 per GB-second ([pricing](https://aws.amazon.com/lambda/pricing/)) | less than $0.0001 |
| DynamoDB on demand, 14 writes and a few reads | $0.625 per million writes, $0.125 per million reads ([pricing](https://aws.amazon.com/dynamodb/pricing/on-demand/)) | less than $0.0001 |
| HCP Terraform Essentials, 5 managed resources | $0.10 per resource per month, rated $0.00013 per hour ([HashiCorp pricing](https://www.hashicorp.com/en/pricing)); a $500 trial credit for a new HCP sign-up is advertised there | $0.0007 |
| Container image on GHCR, GitHub Actions | free for public packages ([docs](https://docs.github.com/en/billing/concepts/product-billing/github-packages)) | $0 |
| **Total** | | **about $0.03** |

Three full rehearsals of an hour each: under $0.10. **If you forget to destroy**, one month of the
host is about $18: EC2 $13.72 (730 h x $0.0188) + IPv4 $3.65 + EBS $0.64.

Not priced: CloudWatch Logs ingestion (tiny, not checked), data transfer out (a few KB), the SAM
artifact bucket (a few KB). The pricing page of HashiCorp did not show a free plan when read (the
answer to its FAQ "Is there still a free version?" did not load), so none is assumed. A new AWS
account may also have free-tier credits; none is assumed.

## Destroy and verify

1. HCP workspace: Settings, Destruction and Deletion, **Queue destroy plan**, confirm; wait for
   "Applied". (Or `terraform destroy` from `infra/terraform/ec2-docker-host` with the HCP backend.)
2. The API stack: `sam delete --stack-name practice-exam-api --region <region>`.
3. Check, with the read-only profile (the tag comes from the provider's `default_tags`):

   ```bash
   aws ec2 describe-instances --filters "Name=tag:Project,Values=practice-exam-playwright-scraper" \
     --query "Reservations[].Instances[].[InstanceId,State.Name]" --output text   # empty or terminated
   aws ec2 describe-security-groups --filters "Name=tag:Project,Values=practice-exam-playwright-scraper" \
     --query "SecurityGroups[].GroupId" --output text                               # empty
   aws ec2 describe-addresses --query "Addresses[].PublicIp" --output text          # empty
   aws ec2 describe-volumes --filters Name=status,Values=available --query "Volumes[].VolumeId" --output text   # empty
   aws cloudformation list-stacks --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE \
     --query "StackSummaries[].StackName" --output text                             # no practice-exam-api
   aws dynamodb list-tables --query TableNames --output text                        # no table of the stack
   aws logs describe-log-groups --log-group-name-prefix /aws/lambda/practice-exam-api \
     --query "logGroups[].logGroupName" --output text                               # may remain: delete it
   ```

4. The Lambda log group is created by Lambda, not by the stack, and is expected to survive the
   stack: delete it with `aws logs delete-log-group --log-group-name <name>`. The SAM artifact
   bucket (`aws-sam-cli-managed-default`, if `--resolve-s3` created it) also stays; empty it and
   delete its stack if you want no residue.
5. HCP: the workspace shows 0 resources; delete the workspace if it was for this only; revoke the
   API token.
6. AWS and GitHub: delete the IAM user and its access key (or the OIDC role); remove the GitHub
   secret and variables you added; delete the GHCR package version if you do not need it.
7. The next day, look at Cost Explorer (data lags by up to a day) and at the budget alert.

## What was rehearsed locally

The host part of shots 5 to 8 was run on one PC without Docker, with the same settings the container
receives: the Questions API on one port, `exam-bot serve --serve-sample` on another with only
`EXAM_BOT_STORE=http` and `EXAM_BOT_API_URL` in the environment (a real Chrome, the sample site
served by the bot itself). Observed output, 2026-12-28:

```text
GET  /ok       {'API_status': 'OK'}
GET  /run/1    {'exam': 1, 'status': 'idle', 'attempts': [], 'mastered': False}
POST /run/1    {'message': 'task queued..'}
GET  /run/1    {"exam": 1, "status": "finished", "attempts": [
                 {"number": 1, "correct": 2, "total": 5, "percent": 40,  "new_answers": 8},
                 {"number": 2, "correct": 5, "total": 5, "percent": 100, "new_answers": 6}], "mastered": true}
GET  /api/v1/questions/   Count 14, 7 correct
```

That is shots 5 to 8 on a laptop. It proves the code path; it says nothing about the image, the
host, the network or the cloud.

## Not verified

- Anything in AWS, HCP Terraform or GitHub Actions: no account was contacted.
- That the Docker image builds, starts, and that Chromium launches in it.
- That `t3a.nano` is too small (expected) and that `t3a.small` is enough (expected).
- The IAM policy above: derived from the resources, never run against a plan.
- The duration of the first boot and of an attempt on the host.
- That the SAM stack deploys (`sam validate --lint` passed earlier; it has not been deployed) and
  that the API Gateway stage prefix (`/Prod`) works with the bot's address building: the bot appends
  `/api/v1/questions` to the base address, and the Lambda sets `ROOT_PATH` to the stage.
- Prices change. They were read on 2026-12-28.
