# Fixture provenance

The benchmark fixture is [FrontRow](https://github.com/majdukovic/frontrow), an MIT-licensed Expo/React Native QA demo app maintained by Mate Ajdukovic and contributors.

Pinned upstream commit:

```text
7c8e827c099803525ccc25bab9cab8fba0bbdddd
```

Why this fixture works for a cross-framework comparison:

- React Native 0.81.5 with the New Architecture enabled, so gray-box tools exercise a current runtime instead of a legacy sample.
- `src/testIds.ts` is the single source of test IDs.
- The native demo screen exposes the same identifiers as Android `contentDescription` and iOS `accessibilityIdentifier`.
- The deep link `frontrow://e2e/setup` seeds a signed-in demo user for stateful flows.
- Demo credentials are `demo@frontrow.app` / `demo1234`.

The MIT license text is preserved in `FRONTROW-LICENSE.txt`. Files copied verbatim from upstream are marked in their first comment or in this directory's README.
