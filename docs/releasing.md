# Releasing

1. Merge pull requests into `develop`. Each user-visible change brings a changelog fragment.
2. Assemble the changelog on `develop` with a pull request:
   `python3 <icl-common-infra>/scripts/changelog_tool.py assemble --version 1.2.0 --date YYYY-MM-DD`.
   This creates the `## [1.2.0]` section. Without it, the first job of the Release workflow fails for a final release. A pre-release (`v1.2.0-rc.1`) does not need this step. Its notes are the fragments in `changelog.d/`, which stay there for the final release. To print the notes of a release, use `changelog_tool.py notes --version 1.2.0 --allow-pending`.
3. After the merge, run `gh workflow run tag-release.yml --ref develop -f tag=v1.2.0`. The workflow puts the tag on the
   newest commit of `develop`. It signs the tag with the organisation's release key and pushes it. The tag must point at a
   commit on `develop` and must be semantic version form. A suffix such as `-rc.1` makes a pre-release.
   The version before the suffix must equal `VERSION` in `CMakeLists.txt` and `version` in `vcpkg.json`. If it does not, the Release workflow stops at its first job. Change them in the pull request that assembles the changelog.
4. The Release workflow builds the Linux, macOS and Windows packages. The repository variable `SIGN_WINDOWS` controls the signing of the Windows binaries: `false`, `test` or `production`. The Linux package must start on Ubuntu 24.04 (glibc 2.39). The `check-glibc-floor` step fails the job when the package needs a newer glibc. One function from the newest runner can cause that. If a project needs a newer glibc, it passes `allowed` and gives the reason here. The macOS package is not signed or notarised. No workflow reads the variable `SIGN_MACOS`, and there is no notarisation job (checked 16 December 2026).
5. The publish job runs in the `release` environment, which takes only tags `v*`. It has no required reviewer, so it does not wait. It writes `SHA512SUMS`, detached GPG signatures, an SPDX SBOM and build provenance. Then it creates the GitHub Release. For a final release, it also fast-forwards `main` to the tag.

`main` only ever moves by that fast-forward. A final release then moves the branch `site` to the tag, which publishes
the site.

## The site

The live site (<https://iainchesworthlabs.com/heart-boom-maths/>) shows the latest **final** release. The web version of the game under `app/` is from that release. After the publish job makes the release, the job `Move the site branch` moves `site` to the tag. Then `docs.yml` builds the pages and the game of that tag and deploys them. A pre-release (a tag
with a suffix, such as `v1.0.0-rc.1`) does not move `site`. Check the run of `Docs` that the push to `site` started.

The move is always a fast-forward. Between releases a change to the pages alone can go live without a release
([Publishing the site between releases](ci.md#publishing-the-site-between-releases)). That puts commits on `site` that the tag does not have. The job compares the tag with `site`:

- No branch: it is created at the tagged commit.
- The tag is ahead of `site`, or the same: `site` moves to the tagged commit.
- Each has commits that the other does not have (after a pages-only publish). The job makes a merge commit with the tree of the tag, and `site` and the tag are its parents. Then `site` moves to it. The tag already contains the pages published between the releases, because they came from `develop`.
- `site` is already past the tag (a re-run of an old release): it is left alone, and the job says so.

## Verifying a download

```bash
gpg --verify SHA512SUMS.asc SHA512SUMS
sha512sum --check SHA512SUMS
gh attestation verify <file> --repo iainchesworthlabs/<repository>
```

The public key is `docs/signing-key.asc`. Its fingerprint is published in `SECURITY.md` of the organisation `.github` repository.

## Windows test signing

Test-signed files carry `-testsigned` in the name and are accepted only on machines that trust the
personal CA. Until a production certificate exists, any release can carry them, final or pre-release, and the notes say so. See `docs/test-signing.md` in `icl-common-infra`.

## Phones and tablets

A project that builds for Android or iOS follows section 7.7 of the standard in `icl-common-infra`. It signs and distributes an iOS build with the shared actions of `docs/ios-signing.md` there. An ad-hoc IPA lists the devices'
identifiers and so belongs only in a private repository. Neither a release asset nor a workflow artifact is private in a
public one. So the template ships the TestFlight way only.

### iOS and TestFlight

The `ios` job of `release.yml` builds the **game** (`apps/game`, the `ios-game-release` preset) and sends it to
TestFlight. `apps/ios` is a one-screen UIKit stub. It and `ios-build.yml` stay as the template that a new project copies. The template has these steps: compile, sign, check, validate with Apple and upload. They are not released. `docs/ios.md` has the detail of the
job, of what it checks and of the Game Center rule below.

- **`ios-game-build.yml`** compiles the game unsigned on every change that the iOS build reads, and looks inside the
  bundle with `apps/game/ios/verify_game_app.sh`. It needs no secret. It is not a required check (see `docs/ci.md`).
  `ios-build.yml` does the same for the stub.
- **The `ios` job of `release.yml`** runs only when the repository variable `SIGN_IOS_UPLOAD` is `true`. Without it, the release does not contain iOS. The job imports the certificate and profile (`import-ios-signing`) and reads the profile. It stops if the profile is for a different identifier or expires in less than 14 days. It installs the two Qt kits and configures `ios-game-release` signed, with the build number of the run. It archives and exports an App Store IPA (`export-ios-ipa`), and checks it with `verify_game_app.sh --signed --store`. Then it gives the IPA to `upload-testflight`. A tag, or a manual run
  with `upload_testflight`, uploads. Any other run has Apple validate the IPA and stops. The IPA is a workflow artifact
  for 7 days under the name `ios-appstore`, and is never put on the release.
- **Game Center follows the profile.** The entitlement is requested only when the provisioning profile carries it
  (`HEART_BOOM_MATHS_IOS_GAME_CENTER`, set by the job from the profile). Without it the build is signed and goes to
  TestFlight, and the sign-in to Game Center fails in the game with no message. The job prints which it selected.
- **iCloud sync follows the profile, the same way.** The key-value store entitlement
  (`com.apple.developer.ubiquity-kvstore-identifier`) is requested (`HEART_BOOM_MATHS_IOS_ICLOUD`) only when the profile carries it with one of two values. They are `TEAMID.*` (the usual one) and `TEAMID.com.iainchesworthlabs.heartboommaths`.
  The app itself asks for the full value. Without it the build is signed and goes to
  TestFlight with no iCloud sync switch in Settings. The job prints which it selected.
- **Running it by hand.** `gh workflow run release.yml --ref <branch>` builds and signs the game and has Apple validate
  it. Add `-f upload_testflight=true` to upload the build to TestFlight from a branch with no tag. The other release jobs
  run too. The iOS one is `Package (iOS)`.
- **One identifier.** `HEART_BOOM_MATHS_APPLICATION_ID` in `CMakeLists.txt` is the bundle identifier
  (`com.iainchesworthlabs.<app>`, the same string as the Android application id). The iOS workflows repeat it as
  `BUNDLE_ID`, and `verify_app.sh` fails when the bundle says otherwise. `tools/instantiate.py` sets all three.
- **Build number.** `CFBundleVersion` is `HEART_BOOM_MATHS_IOS_BUILD_NUMBER` (the run number in the release job), or the
  project version when empty. TestFlight refuses a number that is not higher than every earlier one for the same version.
- **Property list.** `ITSAppUsesNonExemptEncryption` is `false`, which is the owner's declaration to Apple that the
  application uses no encryption beyond the system's. Change it only if that stops being true. The check refuses usage
  text for a permission the application does not ask for. Safe areas are the application's: the UIKit sample lays out in
  `safeAreaLayoutGuide`. A Qt Quick application reads `SafeArea.margins` (Qt 6.9 or later).
- **Signing names.** The signing needs these organisation secrets, shared with the repository: `IOS_DIST_CERT_P12_BASE64`, `IOS_DIST_CERT_PASSWORD`, `APPSTORE_API_KEY_ID`, `APPSTORE_API_ISSUER_ID` and `APPSTORE_API_PRIVATE_KEY`. It also needs the repository secret `IOS_PROVISIONING_PROFILE_BASE64` and the repository variable `SIGN_IOS_UPLOAD`.

What the owner does in Apple's developer portal and App Store Connect, once per application (details in
`docs/ios-signing.md` of `icl-common-infra`):

1. Identifiers: register an explicit App ID for the bundle identifier.
2. Profiles, Distribution: an **App Store Connect** profile for that App ID and the Apple Distribution certificate, with no
   devices. Its base64 is the secret `IOS_PROVISIONING_PROFILE_BASE64`.
3. App Store Connect, Apps, New App: select iOS and the bundle identifier. Give a name that is unique in the App Store, and any SKU. The name below the icon comes from `CFBundleDisplayName`, which is `HEART_BOOM_MATHS_DISPLAY_NAME`.
4. TestFlight tab: an Internal Testing group with the testers.
5. Add the repository to the selected repositories of the organisation secrets above, and set `SIGN_IOS_UPLOAD` to `true`.
6. For the Game Center score, turn the **Game Center** capability on for the App ID. A first TestFlight build does not need it. Make the App Store profile again and set the secret again. Then create the leaderboard with the `Game Center` workflow and add it to the app version (`docs/ios.md`, "The leaderboard"). The store, but not TestFlight, also needs the final app icon. The privacy and support pages must be live at their addresses ([The site](#the-site)).
7. For iCloud sync, turn the **iCloud** capability on for the App ID. A first TestFlight build does not need it. Select **Key-value storage**, but not iCloud Documents or CloudKit. When Game Center and iCloud are both on, make the App Store profile again and set the secret again. Then do the two-device and child-account tests of `docs/ios.md`.

The agent that works in the repository does none of these: secrets, variables and the Apple account are the owner's.

### Android and Google Play

`apps/game/android` holds the manifest and resources, and `cmake/HbmAndroid.cmake` holds the identity and version of the package. `docs/android.md` describes the build and the checks.

- **`android-build.yml`** builds the unsigned release packages and a debug-signed APK on every change that the Android build reads. It looks inside them with `apps/game/android/verify_package.sh` (no permission, not debuggable in the release, one architecture). It needs no secret and is not a required check (see `docs/ci.md`).
- **The `android` job of `release.yml`** runs only when the repository variable `SIGN_ANDROID_UPLOAD` is `true`. Without it, the release does not contain Android and the job reads no signing secret. The job writes the upload key from the secrets to a file that only the job's user can read. It builds with `QT_ANDROID_SIGN_AAB` and `QT_ANDROID_SIGN_APK`. Qt reads the key from `QT_ANDROID_KEYSTORE_PATH`, `_ALIAS`, `_STORE_PASS` and `_KEY_PASS`. The job checks the signed APK (not debuggable, no permission, not signed with Android's debug key) and the AAB (`jarsigner -verify`). Then it removes the key and keeps the packages as the workflow artifact `android-aab-signed` for 7 days. It does not upload to Google Play and does not put anything on the
  release (only an artifact named `release-*` goes there). The owner adds the AAB to the internal testing track by hand.
  The job did not run yet. It needs the owner's key, and the first run is its test. Run it on a branch first (`gh workflow run release.yml --ref <branch>`). That signs and checks but publishes nothing.
- **One identifier.** `HEART_BOOM_MATHS_APPLICATION_ID` in `CMakeLists.txt` is the application id, the same string as the
  iOS bundle identifier. `android-build.yml` does not repeat it. `verify_package.sh` holds the package to it.
- **Version code.** The number of the run (`ICL_BUILD_NUMBER`), which only grows, and Play refuses a number that is not
  higher than every earlier upload. Upload only builds of `release.yml`: each workflow has its own run number.
- **Signing names.** The signing needs these organisation secrets, shared with the repository: `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and `ANDROID_KEY_PASSWORD`. The standard in `icl-common-infra` uses one upload key for every application. The signing also needs the repository variable `SIGN_ANDROID_UPLOAD`.

What the owner does, once per application (details in `docs/secrets.md` of `icl-common-infra`):

1. In the Play Console, create the application for the id `com.iainchesworthlabs.heartboommaths`. Complete the listing, the content rating, the target audience and the Data safety form (`docs/store/google-play.md`).
2. Select Play App Signing, and register the upload key's certificate. The upload key is the one in the secrets above. Its
   offline copy is the owner's.
3. Add the repository to the selected repositories of the four organisation secrets, and set `SIGN_ANDROID_UPLOAD` to `true`.
4. After a tag, download the `android-aab-signed` artifact of the run. Add the AAB to a release on the internal testing track. Test on devices (`docs/android.md`, "What only a device shows") before production.

The agent that works in the repository does none of these either.
