# Mobile Accessibility Testing: VoiceOver & TalkBack Scripts

Companion repository for the QAPractices guide
[Mobile Accessibility Testing: VoiceOver & TalkBack Scripts](https://qapractices.com/documentation/mobile-accessibility-testing-ios-voiceover-android-talkback/)
([versión en español](https://qapractices.com/es/documentation/mobile-accessibility-testing-ios-voiceover-android-talkback/)).

The companion has three separate pieces: native automation examples, a structured
pass log, and the measured playground automation-boundary data cited by the guide.
No physical-device VoiceOver or TalkBack measurements are fabricated here; the CSV
rows are format examples with `not-run` verdicts until a real pass fills them.

## Layout

```text
ios-xctest/             XCTest audit and VoiceOver utterance examples
android-compose/        Compose accessibility-check example
pass-log/               CSV template, JSON Schema and stdlib validator
automation-boundary/    Playwright + axe-core measurement script and results
```

## iOS XCTest

`ios-xctest/AccessibilityAuditUITests.swift` shows two different layers:

- `performAccessibilityAudit` for automated screen audits. Apple documents it for
  iOS 17.0+ test destinations.
- `XCUIVoiceOverService` for driving VoiceOver and asserting returned utterances.
  Apple lists it for iOS 27.0+ test destinations.

Add the file to a UI testing bundle, then adapt the accessibility identifiers and
expected utterances to your app. The test attaches the transcript to the XCTest
result. The VoiceOver service example is not a substitute for a physical-device
pass; it is a regression oracle for supported systems.

## Android Compose

`android-compose/AccessibilityChecksTest.kt` uses the Compose accessibility test
artifact. Add this dependency to an Android test source set:

```kotlin
androidTestImplementation("androidx.compose.ui:ui-test-junit4-accessibility:1.13.1")
```

Run it on a real device or emulator with API 34+. The class carries
`@SdkSuppress(minSdkVersion = 34)`. Do not treat Robolectric output as evidence:
Android's API reference says these checks are not supported there.

## Pass log

`pass-log/screen-reader-pass-template.csv` is intentionally normalized: one row
per journey step and platform. That keeps device, OS, screen-reader version,
build, cost and evidence metadata unambiguous when TalkBack behaves differently
across Android devices.

Validate the template or a completed log with Python 3.11+:

```bash
python pass-log/validate_pass_log.py pass-log/screen-reader-pass-template.csv
python pass-log/validate_pass_log.py --self-test
```

The validator uses only the Python standard library. `--self-test` is the
negative control: it creates an incomplete `pass` row in a temporary file and
fails if the validator accepts it.

## Automation-boundary measurement

The measurement script scans the 18 `/playground/a11y/*` scenarios in broken and fixed modes
with axe-core 4.13.0, once with default rules and once with the disabled-by-default
`target-size` rule explicitly enabled.

```bash
cd automation-boundary
npm install
npm run measure

# Against a local qapractices-web build instead of production:
BASE_URL=http://127.0.0.1:4173 npm run measure
```

The script rewrites `axe-playground-results.json` and `.csv`. It exits non-zero
when a declared axe gate stops discriminating broken from fixed, when the explicit
`target-size` scan loses that discrimination, or when fixed mode retains unexpected
default violations. Those are the sabotage points for independent verification.

`npm run probe` runs the complementary observable-pass measurement on the five
exercises linked by the guide. It uses the Chromium accessibility tree through
CDP for names, invalid state, descriptions and live-region roles, real Tab
keypresses for focus order, and CSS geometry for target size. It rewrites
`observable-pass-results.json` and `.csv`, then exits non-zero if any broken/fixed
pair stops exposing its documented difference:

```bash
BASE_URL=http://127.0.0.1:4173 npm run probe
```

The checked-in results were produced on 2026-12-26 against a local production
build of qapractices-web. They measure web WCAG exercises. They are not VoiceOver
or TalkBack simulations and must not be read as native mobile coverage data.

## Version references

| Piece | Verified version or requirement |
|---|---|
| axe-core | 4.13.0 |
| Playwright | 1.66.1 |
| Compose accessibility tests | `ui-test-junit4-accessibility` 1.13.1 |
| Android runtime for Compose checks | API 34+; not Robolectric |
| XCTest accessibility audit | iOS 17.0+ test destination |
| XCUIVoiceOverService | iOS 27.0+ test destination; Xcode 16.3+ |
| Pass-log validator | Python 3.11+ |
