# Google Play listing (draft)

> **Draft text for the owner's review.** Nothing here was filed or submitted. Every line marked "verify" must be checked against Google's current text in Play Console on the day of submission. Character limits are those known when this was written (verify).

> The rules in [Compliance](../COMPLIANCE.md) apply. The steps are in the [release checklist](../release-checklist.md). The shared copy is in the [App Store draft](app-store.md). This page records only what is different.

## Where Google Play stands (16 December 2026)

> **Parked on 17 December 2026.** The owner decided not to publish to Google Play for now. v1.0 ships without Android. Do nothing below until the owner starts this work again. Then check the text against Google's rules of that day.

Nothing is filed. There is no account, app record or upload key yet. The `android` job of `release.yml` never ran, because it is off until `SIGN_ANDROID_UPLOAD` is `true` (see [Releasing](../releasing.md)). Everything below the owner's list is ready to paste.

**Ready, made by the assistant:**

- The answers in this file: short and full description, target audience, content rating, Data safety, permissions, advertising, export.
- The graphics. `tools/store/make_creative_assets.py` and `tools/store/make_screenshots.py` draw them into `private/store-art/` (never committed). The icon is `play/icon-512.png`, and the feature graphic is `play/feature-graphic.png` (1024 by 500). The phone screenshots are in `captioned/android-phone` and `plain/android-phone`, six each, at 1080 by 2160 (exactly 2:1). Copies are in `play/phone-captioned` and `play/phone-plain`. The iPhone pictures are too tall for Play, which takes at most 2:1.
- The full description without its Game Center and iCloud sections, as a text file in the same folder (`full-description.txt`, 1,634 characters).
- The package identifier is `com.iainchesworthlabs.heartboommaths`. The release package asks for no permission (`verify_package.sh` checks it on every build).

**Only the owner can do:**

1. Create the Play Console developer account and pay its registration fee. Then pass Google's identity check. Select personal or organisation (an organisation needs a D-U-N-S number). A new personal account must run a closed test before it can publish to production. The test needs a number of testers and a number of days. Verify the current numbers, because they set the length of the release.
2. Give the public contact details that Play shows. Declare the trader status, which Play and Apple ask for in the European Union. Supply the public email address.
3. Create the app: name, language, game, free. Then make the declarations. For ads, select none. For app access, select all functionality without sign-in. For Families and target audience, use the answers below.
4. Turn on Play App Signing and register the upload key's certificate. Set `SIGN_ANDROID_UPLOAD` to `true` and add the repository to the four Android organisation secrets. Then tell the assistant. The assistant runs `release.yml` once on a branch to test the signing. That run publishes nothing.
5. Fill in the store listing, content rating, target audience, Data safety, and the privacy policy URL, pasting from this file.
6. After the tag, download the `android-aab-signed` artifact and put the AAB on the internal testing track, with testers. Run the Android checks of [the release checklist](../release-checklist.md) on a real device with a Family Link child account. Then promote to production and press the submit button.

**Recommended answers for the open decisions:**

- Target age groups: **6 to 8 and 9 to 12**, not "5 and under". Apple's band is 6 to 8. The band "5 and under" puts the game under extra review. The public copy says 5 to 12 at present. The owner decides whether it stays (see [Decisions](../DECISIONS.md)).
- Application type: Game. Category: Educational, or Puzzle if Educational is refused. Price: free.
- Everything else as the tables below.

## App name (limit 30)

The candidates are the same as on the App Store: Heart Boom Maths, Heart Boom Math, Heart Boom Sums. Availability is **unchecked and is a human task**. Play does not permit promotional words in the title (verify).

## Short description (limit 80)

`Answer ten sums a level before the heart bomb pops. No ads, no accounts.` (72)

## Full description (limit 4,000)

Use the description in the [App Store draft](app-store.md), with two changes. Replace its `ICLOUD SYNC` section with the `no-icloud-replacement` block, and delete its `GAME CENTER` section. This is because v1 on Android has no iCloud sync and does not use Play Games Services.

## Category and tags

| Field | Suggestion | Note |
|---|---|---|
| Application type | Game | Owner decides between Game and App |
| Category | Educational (games), or Puzzle | Owner decides |
| Tags | Up to five from Play's list (verify) | Pick those about maths and puzzles |

## Contact details and policy

| Field | Value |
|---|---|
| Privacy policy URL | `https://iainchesworthlabs.com/heart-boom-maths/privacy/` (the [privacy policy](../privacy.md)) |
| Email | Owner to supply. Play shows it publicly |
| Website | Optional. The repository page |
| Price | Owner to decide (the text assumes a free app) |
| Developer account type | Owner to decide. Google has extra testing rules for newer personal accounts, and an organisation account needs an identity check (verify) |

## Target audience and content

| Question | Answer |
|---|---|
| Target age groups | The groups that cover 5 to 12 (Play offers 5 and under, 6 to 8, and 9 to 12). Verify the group names |
| Does the app appeal to children | Yes. It is made for them |
| Ads | No ads |
| App access | All functionality is available without sign-in. No login details to give |

Choosing any group under 13 puts the app under the Families policy. Points that apply (verify against the current Families policy text, see [Compliance](../COMPLIANCE.md)):

- A privacy policy, linked from the listing.
- No ads, so no ad SDK needs to be certified. The game has none.
- No collection of personal data from children. The game collects none.
- No request for sensitive permissions, and no location. The game asks for none. Check the merged manifest for every release (see the checklist).
- Content must suit all the age groups selected. A game for 5 and under is judged by that group.
- Links out of the game open only behind a parental gate.
- Google also offers an optional "Designed for Families" label and a "Teacher approved" programme. Both are optional and out of scope for v1.

## Content rating (IARC questionnaire)

Category: game. Answers, from what the app does (verify the questions as shown):

| Topic | Answer |
|---|---|
| Violence | No. The bomb pops into a star burst and nothing is harmed. The word "bomb" and the explosion art are the likeliest point of challenge, so describe the art if asked. If the result is above the lowest rating, the owner and the designer decide whether to change the art |
| Blood, fear, sexuality, language, drugs, gambling | No |
| Simulated gambling | No. Coins cannot be bought or cashed out |
| Users can interact or exchange content | No |
| Shares the user's location | No |
| Digital purchases | No |
| Unrestricted web access | No |

Expected result: the lowest rating in each region (PEGI 3, ESRB Everyone) per [Compliance](../COMPLIANCE.md).

## Data safety form

| Question | Answer |
|---|---|
| Does the app collect or share any of the required user data types | No |
| Is all user data encrypted in transit | Not asked when nothing is collected (verify) |
| Can users request that data is deleted | Not applicable. The app has no accounts, and the saved file is removed by uninstalling or clearing the app's storage |
| Independent security review | No |

The privacy policy URL on the form must be the same as on the listing.

## Permissions

None. A game that makes no network request of its own does not usually need the internet permission. Check the merged manifest of the release bundle and compare it with this page (verify). If a permission appears, find out why before release, and update the form and the policy.

## Advertising, purchases and Play Games

None of the three. There is no ad code, no in-app product and no Play Games Services (`NullScoreService` on Android).

## Export

Google has no export compliance form. The US export-laws declaration in Play Console is answered with no encryption beyond the operating system's (verify).

## Graphics and screenshots

Screens as in the [App Store draft](app-store.md), from the real app, with a made-up nickname in any top 10.

| Asset | Size | Note |
|---|---|---|
| App icon | 512 by 512 | Owner or designer supplies |
| Feature graphic | 1024 by 500 | Owner or designer supplies |
| Phone screenshots | Two to eight, portrait | Same six screens as the App Store shot list (verify the size rules) |
| Tablet screenshots | Optional but advised | Regular layout, boards CP9 and CP10 |
