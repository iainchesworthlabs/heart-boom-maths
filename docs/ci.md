# Continuous integration

The workflows in `.github/workflows/` call reusable workflows in `icl-common-infra`, pinned by
commit SHA. The CMake modules in `cmake/icl` are a copy from the same commit. To take a new tag, use `tools/ci/repin.py`, which moves both, in a separate pull request. Dependabot's own bump of those lines leaves the modules
behind and fails the Plan job.

## What runs

| Event | Jobs |
|---|---|
| Draft pull request | Policy, Plan, Project rules, workflow analysis, dependency scan |
| Ready pull request | Above, plus Linux release, sanitizer and profile builds and coverage |
| Merge queue | Above, plus Linux debug and TSan, macOS, Windows release and ASan |
| Push to `develop` | The same without macOS, which the merge queue built before, and without the dependency scan |
| Change to what the iOS build reads (a path filter), or a manual run | iOS compile checks (`ios-build.yml` for the stub, `ios-game-build.yml` for the game, not required) |
| Change to what the Android build reads (a path filter), or a manual run | Android compile check (`android-build.yml`, not required) |
| Change to what the browser build reads (a path filter), or a manual run | WebAssembly build (`wasm-build.yml`, not required) |
| Pull request that changes the site | Pages build and checks, and a preview (`docs.yml`, not required) ([The site](#the-site)) |
| Push to `develop` that changes a site file, or a manual run | Publish the site (`publish-site.yml`) |
| Push to `site` | Guard, build of the pages and the web game, deploy (`docs.yml`) |
| A manual run only | Game Center in App Store Connect (`game-center.yml`): lists the changes and does not make them. `apply=true` on `develop` makes the changes ([iOS](ios.md#the-leaderboard)) |
| Nightly | CodeQL (`codeql.yml`), `nightly.yml` (sanitizers, static analysis and the dependency audit, below), and the performance tests (`perf.yml`, not required, also by hand) |
| Tag `v*` | Release |

The Plan job reads `.github/ci/plan.json`. A change to documentation only builds nothing. A path
the plan does not recognise builds everything.

## Nightly

`nightly.yml` runs at 02:37 UTC (and by hand: `gh workflow run nightly.yml --ref <branch>`, with `-f jobs=clang-tidy,cppcheck` to run
only some groups) against `develop`. No ruleset names it, so it cannot block a merge. Its jobs select runners the way the
pull request gate does (`CI_RUNNER_MODE`, above). One run at a time: a night that is still going finishes before the
next starts. `docs/testing.md`, "Nightly checks", says what each job catches, how to run it by hand and how to read a failure.

| Job | What it runs | Runner | About |
|---|---|---|---|
| Sanitizer (Clang ASan -O1) | Every test label but `perf` and `fuzz`, `ui` on the offscreen platform, under AddressSanitizer and LeakSanitizer (preset `linux-asan-o1`) | Linux | 20 to 30 min |
| Sanitizer (Clang UBSan) | The same under UndefinedBehaviorSanitizer alone, `-fno-sanitize-recover=all` (`linux-ubsan`) | Linux | 20 to 30 min |
| Sanitizer (Clang TSan) | The same under ThreadSanitizer (`linux-tsan`) | Linux | 20 to 30 min |
| Sanitizer (GCC ASan and UBSan) | The same under GCC's runtimes (`linux-asan-ubsan`, built with GCC) | Linux | 20 to 30 min |
| Sanitizer (MSVC ASan /O1) | The same under MSVC's AddressSanitizer (`windows-msvc-asan`) | Windows | 30 to 45 min |
| Sanitizer (Apple Clang ASan and UBSan) | The same with Apple Clang (`macos-asan-ubsan`) | macOS, always hosted | 20 to 30 min |
| clang-tidy | `.clang-tidy`'s curated checks over `libs/core` and `apps/game`, counted against the baseline | Linux | 15 to 25 min |
| cppcheck | `warning`, `performance` and `portability` checks, counted against the baseline | Linux | 2 to 5 min |
| GCC analyzer | `libs/core` built with `-fanalyzer`, counted against the baseline | Linux | 5 to 10 min |
| MSVC analyze | Whole project built with `/analyze` and the C++ Core Guidelines checker (preset `windows-msvc-analyze`), counted against the baseline. No tests | Windows | 30 to 45 min |
| Dependencies | vcpkg port licences against GPL-3.0-or-later (fails), `pip-audit` of `requirements/docs.txt` (fails), freshness of the vcpkg baseline, ports, Qt, CMake and the NDK (informs) | Linux | 3 to 5 min |
| Xcode 27 | The macOS release build and its tests with Xcode 27 (`macos-release`). It cannot fail the run, and Nightly status does not wait for it | macOS, always hosted | 5 min, after a wait for the runner |
| Nightly status | One table of every job and leg, with its time and a link. It updates the permanent `nightly` issue (`nightly-report` of `icl-common-infra`). The run is red when any job is red | Hosted Linux | 1 min |

The durations are estimates from local runs and have not yet been measured on the runners. The
static analysers write SARIF to code scanning (`security-events: write`, in those jobs only) and keep
their logs for 14 days as artifacts. The sanitizer options are the `env` block at the top of the workflow.

CodeQL (`codeql.yml`, 18:17 UTC) analyses every C++ file, in four builds. Objective-C++ (`.mm`) is not a language it
reads.

| Build | What it reads |
|---|---|
| `linux-codeql`, with the Qt kit of `.github/toolchain-versions.json` and Qt Multimedia | `libs/core`, `apps/game`, every test, the store screenshot program, the variants an ordinary build selects between, and the other platforms' files that are plain C++ (`tools/codeql/`) |
| Windows (MSVC) | The Direct3D 11 profiling context and the Windows process memory of the performance tests |
| Android (arm64-v8a) | Android's haptics, through JNI |
| WebAssembly | The browser's page and haptics, through Emscripten |

A new file under `apps/game/src/platform/` that is plain C++ goes in the list in `tools/codeql/target.cmake`.

Every build keeps CMake's C++ module scan off. With it on, GCC gets module flags and CodeQL skips every file compiled
with them, while the run still passes. Each "Analyze" step's log says how much that build read: `CodeQL scanned N out of
M C++ files`.

## Runners

Where the jobs run is one setting, the `CI_RUNNER_MODE` repository variable. It is read fresh on every run.

| Mode | Linux and Windows jobs run on | Labels |
|---|---|---|
| unset or `hosted` | GitHub-hosted images (the default) | `ubuntu-26.04`, `windows-2025` |
| `self-hosted` | The organisation's on-premises fleet (runner group *Labs CI Runners*) | `self-hosted`, `Linux` or `Windows`, `X64`, `shared` |
| `overflow` | The same fleet, plus AWS spot instances that start when the fleet is busy (runner group *ci-aws-overflow*) | `self-hosted`, `Linux` or `Windows`, `X64` |

macOS legs, the zizmor job and **CI Status** always stay hosted. CI Status must report even when a fleet is down.

```bash
gh variable set CI_RUNNER_MODE --body overflow     # on: self-hosted or overflow
gh variable delete CI_RUNNER_MODE                  # off: back to hosted
gh workflow run ci.yml --ref <branch> -f runner_mode=overflow   # one run only, the variable untouched
```

- **Pull requests from forks always run hosted**, whatever the variable says. Fork code must not reach a runner inside
  the owner's network, and this repository is public.
- **The difference between `self-hosted` and `overflow` is the `shared` label.** The AWS dispatcher launches a spot
  instance only for a job whose labels are exactly `self-hosted, Linux, X64` (or the Windows equivalent). A job that also
  carries `shared` is never sent to AWS.
- **`overflow` needs two grants outside this repository.** The repository must be in the *ci-aws-overflow* runner group
  (done), and listed in `repository_white_list` in `ci-runners/terraform-aws/terraform.tfvars`, which takes a Terraform
  apply. Without the second, a job waits for the on-premises fleet only. The owner does the apply on their computer with
  the AWS profile `ci-runners-terraform`, as the documentation of `ci-runners` describes.
- **A dead fleet leaves jobs queued, not failed.** Delete the variable and re-run them.
- **Faster off switches for AWS only:** remove the repository from the *ci-aws-overflow* group (takes effect at once),
  or set `overflow_enabled = false` in `ci-runners` (needs an apply). The AWS budget also cuts launches off by itself at
  its monthly limit.
- **Try a mode with `workflow_dispatch` before setting the variable.** The shared build workflow did not yet run on the self-hosted images with this project's Qt and MSVC pins.

## Required checks

Two jobs defined in `ci.yml` are the required checks: **CI Status** and **Scan dependency diff**.
CI Status fails when any job failed or was cancelled, and when a job the plan asked for was
skipped. The merge queue waits up to 360 minutes for them, because a Mac runner can take hours to
start (`.github/rulesets/merge-queue-develop.json`). Do not require checks from the called workflows
by name. Their names carry the caller's job name as a prefix.

`ios-build.yml` is a separate workflow for two reasons. A macOS runner costs more, and a required check that a path filter stops never reports. It compiles `apps/ios` unsigned with the `ios-release` preset and looks inside
the bundle. It needs no secret. The signed build and the TestFlight upload are the `ios` job of `release.yml`
(`docs/releasing.md`).

`ios-game-build.yml` is the same type of workflow for the whole game. It installs vcpkg and the macOS and iOS Qt kits, configures the `ios-game-release` preset and builds unsigned. Then it checks the bundle with `apps/game/ios/verify_game_app.sh`: orientations, capabilities, frameworks, the profiler, size, and the entitlements file that CMake writes. It keeps its logs for a week when it fails.

The `ios` job of `release.yml` reads the provisioning profile. It sets `HEART_BOOM_MATHS_IOS_GAME_CENTER` and `HEART_BOOM_MATHS_IOS_ICLOUD` to ON only when the profile has the applicable entitlement. The iCloud one must have the value `TEAMID.<bundle id>`. Then the job checks the signed IPA against those settings (`verify_game_app.sh --game-center ... --icloud ...`) and prints both in the job summary. See [iOS, Game Center and iCloud sync](ios.md).

`android-build.yml` is separate for the same reason: the Qt kits are a download of several gigabytes. It builds the
`android-arm64-release` and `android-arm64-debug` presets on a Linux runner, with the SDK, NDK and JDK that `.github/toolchain-versions.json` pins. `apps/game/android/verify_package.sh` fails when a package asks for any permission, is debuggable in the release, or contains more than `arm64-v8a`. It needs no secret and runs nothing on a
device. The signed build is the `android` job of `release.yml`, which runs only when the repository variable
`SIGN_ANDROID_UPLOAD` is `true` (`docs/releasing.md`). `docs/android.md` lists the checks that need a device.

`perf.yml` runs the performance tests (label `perf`, [Performance tests](testing.md#performance-tests)) on the hosted Linux
release build once a night and on `workflow_dispatch`. It is not a required check and never runs on a pull request or the merge queue. It ignores `CI_RUNNER_MODE` and stays on the hosted runner class, so that you can compare one night with the next.

The job summary holds the table of every test against its budget. The artifact `perf-results-linux-release` holds the per-test JSON, `summary.json` and `summary.csv`. The jobs of `ci.yml` never build these tests (the `*-perf` presets do), so
the shared test runner's optional `perf` phase finds nothing to run there.

`wasm-build.yml` is separate for the same reason. It has three jobs:

- Build the rules for Node, and compare eight games with the native build.
- Build the game for the browser, and check the site and its size against a budget. The budget is `gzip-budget-bytes` of the `web-build` action, a placeholder to confirm.
- Open the site in Chrome.

 It installs the
Emscripten release of `.github/toolchain-versions.json` (the one Qt's kit demands) and two Qt kits (desktop for the host
tools, WebAssembly). The build of the game is the composite action `.github/actions/web-build`, which the publish of the
site uses too. `docs/web.md` has the detail. 

The Project rules job of `ci.yml` also checks these items:

- The page template reaches nothing outside itself.
- The documents keep the writing rules (`tools/ci/check_ste.py`, `docs/writing-style.md`).
- The site is connected the shared way (`tools/tests/test_publish_site.py`).
- The Game Center sync script and its record agree (`tools/tests/test_game_center_sync.py`).

## The site

<https://iainchesworthlabs.com/heart-boom-maths/> is the project's part of the company site. It has the landing page, the privacy policy at `privacy/`, the support page at `support/` and the web version of the game at `app/`. The privacy and
support addresses are in the store listing and the app opens the first, so they never move.

**What it is made of.** `mkdocs.yml` publishes three pages of `docs/` (`index.md`, `privacy.md`, `support.md`). Every
other page is in `exclude_docs` and stays in the repository. The pages use the template `tools/docs/theme/marketing.html`,
which ships no script, inside the company's header and footer.

Those and `icl.css` are a pinned copy of the company kit in
`tools/docs/site-kit/v1/`. `docs/theme.css` holds the eight colours, and `docs/icl-app.json` is the card the company site
shows for the game. The words of the landing page come from `docs/site/landing.md`.

**What is checked.** The composite action `.github/actions/docs-site` runs `mkdocs build --strict` and then three checks:

- `tools/ci/check_site_kit.py`: the kit has no edits, and the palette passes the company's contrast check.
- `tools/ci/check_site_pages.py`: no script, nothing from another host, links and pictures, and the words of the copy deck.
- `tools/ci/check_ste.py`: the writing rules.

 To look at the site on your computer:

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements/docs.txt
mkdocs serve
```

**How it goes live.** `docs.yml`, from the branch `site` only:

1. `guard` (the shared `site-guard.yml`) checks that the push changed site files and nothing else, or is a release.
2. `web` builds the game with `.github/actions/web-build`, or takes it from the cache when nothing it is built from changed.
3. `assemble` builds the pages and puts the game under `app/`.
4. `deploy` (the shared `docs-deploy-aws.yml`) syncs the result to `heart-boom-maths/` of the company bucket in
   `us-east-1` and invalidates CloudFront. It needs the repository secrets `DOCS_ROLE_ARN`, `DOCS_PREVIEW_ROLE_ARN`,
   `DOCS_BUCKET` and `DOCS_DISTRIBUTION_ID`. Without them it warns and does nothing.

A pull request from this repository gets a preview of the pages at
`https://iainchesworthlabs.com/_preview/heart-boom-maths/pr-<n>/`.

Two things move `site`, both with the release bot's App token: a final release ([Releasing](releasing.md#the-site)) and
the workflow below.

### Publishing the site between releases

A release moves `site`, so without other steps a fix to a page waits for the next release. `publish-site.yml` puts a change that touches
only site files live without a release and without the application CI. The whole flow is the shared one of
`icl-common-infra` (`docs/using.md`, "Publishing the site between releases"), the same in every repository that has a site.

**The site paths.** `tools/docs/site_paths.json` is the one list of what the pages are made of. The `paths:` of the push
trigger in `publish-site.yml` is the same list. `tools/tests/test_publish_site.py` fails when the two lists are different, or when they do not include a file that MkDocs publishes. It also fails when they include the game, its build or a developer page. A new page goes in both.

The game, the build files, the workflows and the changelog are not site paths. So the web game on the site stays at the last release.

**What the workflow does.** A push to `develop` that changes a site path starts it, and so does a run by hand:

```bash
gh workflow run publish-site.yml --ref develop
```

1. `plan` lists the changed files in the job summary. When nothing differs the run ends. While the branch `site`
   does not exist it says so and does nothing.
2. `release` makes one commit of the site files on top of `site` and pushes it, never forced. It runs in the environment `site-release`, which has no required reviewer, so it does not wait. The merge queue already checked the content of `develop`.
3. The push starts `docs.yml`.

**A workflow reaches `site` with a release.** A push to `site` runs `docs.yml` as it is on `site`. So a change to `docs.yml` or to an action starts to work at the next release, not at the next publish.

### Environments

None of them has a required reviewer, so no job waits. Each takes one kind of ref, so a job cannot run in an environment from
the wrong ref:

| Environment | Used by | Takes |
|---|---|---|
| `release` | the publish job of a release (`release.yml`) | tags `v*` |
| `site-release` | `publish-site.yml` | the branch `develop` |
| `game-center` | `game-center.yml`, with `apply=true` | the branch `develop` |

`github-pages` is unused: the site is served from the company bucket, and `docs.yml` records no deployment.

### Setting it up

Done once, by the owner, in this order. The agent does none of it.

1. In `icl-site`, add the app to `infra/lib/apps.ts` and deploy the stack:
   `{ slug: 'heart-boom-maths', repo: 'iainchesworthlabs/heart-boom-maths', repoId: 1457426901, roleName: 'icl-site-deploy-heart-boom-maths', publishRef: 'site' }`.
2. Customise this repository's OIDC subject claim the way the other apps' are:

   ```bash
   echo '{"use_default":false,"include_claim_keys":["repo","context","event_name"]}' | gh api --method PUT repos/iainchesworthlabs/heart-boom-maths/actions/oidc/customization/sub --input -
   ```

3. Set the four secrets from the outputs of the stack (PowerShell). Sign in with `aws login --profile icl-deployer` first:

   ```powershell
   $env:AWS_PROFILE = 'icl-site'
   $o = aws cloudformation describe-stacks --stack-name IclSite --region us-east-1 --query "Stacks[0].Outputs" --output json | ConvertFrom-Json
   function Out($k) { ($o | Where-Object OutputKey -eq $k).OutputValue }
   $r = "iainchesworthlabs/heart-boom-maths"
   Out DeployRoleArnHeartBoomMaths  | gh secret set DOCS_ROLE_ARN --repo $r
   Out PreviewRoleArnHeartBoomMaths | gh secret set DOCS_PREVIEW_ROLE_ARN --repo $r
   Out BucketName                   | gh secret set DOCS_BUCKET --repo $r
   Out DistributionId               | gh secret set DOCS_DISTRIBUTION_ID --repo $r
   ```

4. Create the environment `site-release` with no required reviewer and only the branch `develop`, so the workflow
   publishes without waiting (PowerShell):

   ```powershell
   $r = "repos/iainchesworthlabs/heart-boom-maths/environments/site-release"
   '{"reviewers":[],"deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}' | gh api --method PUT $r --input -
   '{"name":"develop","type":"branch"}' | gh api --method POST "$r/deployment-branch-policies" --input -
   ```

5. After the merge to `develop`, apply the new `branch-names` ruleset in Git Bash, in the repository. It permits the branch `site`:

   ```bash
   id=$(gh api repos/iainchesworthlabs/heart-boom-maths/rulesets --jq '.[] | select(.name=="branch-names") | .id')
   gh api --method PUT repos/iainchesworthlabs/heart-boom-maths/rulesets/$id --input .github/rulesets/branch-names.json
   ```

6. To publish the pages before the first final release, create the branch once by hand. The store listing needs the privacy address. Then `docs.yml` builds and deploys the branch, with the web game of that commit. If you do not do this step, the first final release creates the branch.

   ```bash
   git fetch origin && git push origin origin/develop:refs/heads/site
   ```

7. Add the `site-publish-only` ruleset, so that only the release bot moves `site`. Its App id is the one the
   `main-release-only` ruleset names:

   ```bash
   repo=iainchesworthlabs/heart-boom-maths
   main=$(gh api repos/$repo/rulesets --jq '.[] | select(.name=="main-release-only") | .id')
   app=$(gh api repos/$repo/rulesets/$main --jq '.bypass_actors[] | select(.actor_type=="Integration") | .actor_id')
   sed "s/\"__RELEASE_BOT_APP_ID__\"/$app/" .github/rulesets/site-publish-only.json | gh api --method POST repos/$repo/rulesets --input -
   ```

8. Point the repository at the new address and turn GitHub Pages off:

   ```bash
   gh repo edit iainchesworthlabs/heart-boom-maths --homepage https://iainchesworthlabs.com/heart-boom-maths/
   gh api --method DELETE repos/iainchesworthlabs/heart-boom-maths/pages
   ```

## Run the checks locally

```bash
python3 tools/ci/precheck.py
```

It needs a checkout of `icl-common-infra` next to this repository or in `ICL_COMMON_INFRA`.
