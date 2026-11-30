# Memory Leak Detection Test Cases

## Overview

I once spent two days chasing a leak in a Node.js service. The culprit was a single closure inside a `setInterval` that kept a reference to a 50 MB cache. By the time I found it, the container was restarting every three hours.

The dangerous part is the shape of the failure: no single request breaks. Memory climbs, responses get slower and eventually the OS kills the process. That's why these cases became the checklist I run before any release where memory could be a problem.

Each one covers a concrete place where a leak hides: a frontend route, a backend handler, a timer, a DOM listener or a mobile app returning from the background. The cases use Chrome DevTools, `process.memoryUsage()`, `heapdump`, Valgrind and Xcode Instruments. Every case has preconditions, test data, steps and an expected result I can show to a developer.

![Memory leak detection workflow: establish baseline, apply workload, capture snapshot, compare and analyze, isolate root cause, fix and verify in CI](/assets/images/diagrams/memory-leak-detection-flow.svg)

For broader performance coverage, see the [Performance Testing Guide](/documentation/performance-testing-guide) and the [Load Testing with k6 Guide](/documentation/load-testing-with-k6).

## When to Use

I reach for this suite when a change can keep objects alive past their useful lifetime. In practice, the triggers are unglamorous:

- **Major releases:** a new feature, dependency upgrade or framework change is the fastest way to introduce a leak.
- **After dependency updates:** a newer version can retain objects the old one released. I once traced a leak to a patch bump in a logging library.
- **During endurance testing:** a service that runs 24 hours should keep its memory graph flat. A slow climb is the signature of a leak.
- **Post-incident validation:** after a memory-related outage, I rerun the exact case that reproduced it before calling the fix done.
- **Regression prevention:** automated memory checks in CI stop leaks before they reach production.
- **Mobile app releases:** iOS and Android terminate apps that cross memory limits; a 10-minute real-device run has saved us more than once.

## Test Cases

I pin the runtime before trusting a memory comparison. The companion scripts target Node.js 20+ and Playwright 1.48+; the load and native-analysis rows cite k6 v1.8.3 and Valgrind 3.28.0. A V8 or compiler upgrade can move the heap by itself, so don't compare snapshots across uncontrolled versions.

### Edge Cases and Boundary Values

Most functional runs finish too quickly to expose these extremes. I keep this small list beside the suite because these are the runs that usually force a leak into the open.

| Scenario | Input | Boundary / Edge Type | Expected Result | Automation Note | Priority |
|---|---|---|---|---|---|
| Force garbage collection before snapshot | `global.gc()` or `--expose-gc` flag | GC baseline boundary | Snapshot reflects retained objects, not transient garbage | Node.js 20+ / --expose-gc | High |
| Run workload with zero iterations | 0 repeated actions | Lower boundary | Baseline memory is captured with no growth | Manual or automated baseline | Medium |
| Run workload at declared max capacity | 1,000 iterations or peak VU count | Upper boundary | Memory growth stays below the threshold (e.g., < 10%) | k6 v1.8.3 / Playwright 1.48+ | High |
| Snapshot after component mount/unmount cycles | 100 mount/unmount cycles | Lifecycle boundary | Listener and DOM counts return to baseline | Playwright 1.48+ | High |
| Heap comparison across library versions | Old version vs new version | Version boundary | New version doesn't retain extra objects from the same workload | Manual diff | Medium |

### TC-001: Capture a Baseline Heap Snapshot

Before proving a leak, I need a clean baseline. This case forces a GC and stores the heap snapshot so the rest of the suite has something to compare against.

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-001 | Capture a baseline heap snapshot | Application freshly started; no active user sessions | N/A | 1. Start the app in production mode.<br>2. Open DevTools Memory tab or run `node --heapsnapshot-near-heap-limit=1`.<br>3. Force GC and capture a snapshot.<br>4. Record total heap size. | Heap size is within the documented baseline range for the environment. | Manual / Node.js 20+ | High |

### TC-002: Detect DOM Node Accumulation in an SPA

SPAs leak when components keep references to DOM nodes after unmounting. This case forces a route transition loop and checks that detached nodes don't accumulate.

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-002 | Detect detached DOM node accumulation | SPA with route transitions; DevTools open | 50 route transitions between `/list` and `/detail` | 1. Take a baseline snapshot at `/list`.<br>2. Navigate to `/detail` and back 50 times.<br>3. Force GC and take a second snapshot.<br>4. Compare heap size and detached DOM nodes. | Heap size difference is < 10% of baseline. No detached DOM nodes retained. | Playwright 1.48+ | High |

### TC-003: Validate Memory Stability Over a Long Session

A four-hour run reveals leaks that a five-minute test would miss. This case records heap size at intervals and rejects anything that grows more than 5 MB per hour.

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-003 | Validate 4-hour memory stability | User authenticated; background tasks running | Realistic session with actions every 5 minutes | 1. Log in and record initial heap size.<br>2. Perform user actions every 5 minutes for 4 hours.<br>3. Record final heap size and calculate growth rate. | Memory growth rate is < 5 MB/hour. No `OutOfMemory` errors in logs. | k6 v1.8.3 / Manual endurance test | High |

### TC-004: Verify Event Listeners Are Removed on Unmount

Event listeners left behind are one of the cheapest leaks to fix and one of the easiest to miss. This case mounts and unmounts a component 100 times.

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-004 | Verify event listener cleanup | Component with event listeners; DevTools open | 100 mount and unmount cycles | 1. Record active event listener count at baseline.<br>2. Mount and unmount the component 100 times.<br>3. Force GC and compare listener count. | Active event listener count returns to baseline after unmounting. | Playwright 1.48+ | High |

### TC-005: Detect Backend Heap Growth Under Sustained Load

Backend leaks hide under load. This case sends 1,000 requests over 30 minutes and tracks `heapUsed` to prove the service doesn't retain objects as it processes traffic.

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-005 | Detect backend heap growth | API service running; load generator available | 1,000 requests over 30 minutes | 1. Record baseline `heapUsed` via `process.memoryUsage()`.<br>2. Send sustained load for 30 minutes.<br>3. Force GC and record final `heapUsed`. | Heap growth is < 20% of baseline. No object category grows > 50%. | k6 v1.8.3 + Node.js 20+ heap dump | High |

### TC-006: Validate Mobile App Memory Returns to Baseline

Mobile apps get killed in the background if memory doesn't drop after a user flow. This case checks recovery after returning to the home screen.

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-006 | Validate mobile app memory recovery | Physical iOS or Android device; app installed | 10 minutes of typical user flow | 1. Launch app and record baseline memory.<br>2. Complete a typical user flow.<br>3. Return to the home screen and wait 60 seconds.<br>4. Record final memory. | Memory returns to near baseline. OS doesn't terminate the app. | Manual device profiling | High |

### TC-007: Isolate a Leak to a Specific Library Version

When a dependency bump is the only change, the leak is probably inside that library. This case runs the same workload on two versions and compares retention graphs.

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-007 | Isolate a library version leak | Two builds: old library version and new version | Identical workload for both versions | 1. Run the same workload on the old version for 1 hour.<br>2. Capture a heap dump.<br>3. Repeat on the new version.<br>4. Compare retention graphs. | New version doesn't retain extra library objects that the old version frees. | Node.js 20+ `v8.writeHeapSnapshot()` / Valgrind 3.28.0 | Medium |

### TC-008: Fail CI Build on Memory Regression

The best time to stop a leak is before it merges. This case fails the build when memory growth exceeds 10% compared to the previous green run.

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-008 | Fail CI build on memory regression | CI pipeline can run headless browser or API tests | Baseline from previous green build | 1. Run a standardized workload in CI.<br>2. Capture `process.memoryUsage().heapUsed` or `performance.measureUserAgentSpecificMemory()`.<br>3. Compare against the previous baseline.<br>4. Fail if growth exceeds 10%. | Build passes when memory is stable; fails with a descriptive message when it exceeds the threshold. | GitHub Actions ubuntu-24.04 / Playwright 1.48+ | High |

## Best Practices

1. Always force garbage collection before taking a heap snapshot. Otherwise you measure transient objects, not real leaks.
2. Profile production builds, not development builds with hot reload and source maps. Dev builds inflate memory and hide the real pattern.
3. Test with production-like data. Small datasets hide retention problems; I load at least 10,000 realistic records before I trust a snapshot.
4. Focus on detached DOM nodes in SPAs and closures in long-running services. Those two patterns account for most leaks I've found.
5. Monitor RSS, external and heap memory in Node.js. A buffer leak may not show in the heap, but it will show in RSS.
6. Keep a known-good baseline in version control and compare against it in CI. Without a baseline you're just guessing.
7. Use real devices or emulators with identical OS versions when testing mobile apps. Memory handling differs between Android versions and iOS releases.

## Common Mistakes

1. Confusing intentional cache growth with an unbounded leak. A cache that stops at its limit is fine; a cache that grows forever isn't.
2. Profiling development builds instead of production builds. Hot reload and source maps change the memory profile completely.
3. Ignoring closures and retained function references inside timers or streams. My two-day `setInterval` chase was exactly this.
4. Profiling only the main process in a microservice architecture. Worker processes and background queues leak just as often.
5. Taking snapshots without forcing garbage collection first. You end up chasing objects that would have been cleaned up anyway.
6. Relying only on manual testing and missing slow regressions. Leaks that grow 1 MB per hour are invisible in a 5-minute manual test.

## Related Resources

- [Performance Testing Guide](/documentation/performance-testing-guide)
- [Performance Testing Checklist](/checklists/performance-testing-checklist)
- [Load Testing with k6](/documentation/load-testing-with-k6)
- [Performance and Load Testing Test Cases](/test-cases/performance-load-testing-test-cases)
- [Performance Testing Topic Hub](/topics/performance-testing)
- [Printable Test Cases &amp; Example Scripts (Companion)](https://github.com/MathiasPaulenko/qa-practices-resources/tree/main/resources/test-cases/memory-leak-detection-test-cases)

## Frequently Asked Questions

### What is the difference between memory growth and a memory leak?

Growth stops at the limit you set. A cache that fills to 100 MB and remains at that level is growth. A leak keeps going past the limit and never gives memory back after the work finishes.

### Should I profile on a developer machine or in CI?

Both. Local profiling is fast for root-cause analysis. CI profiling catches regressions on every build. I need both; local finds the leak, CI makes sure it doesn't come back.

### Which tools should I use for Node.js memory leaks?

My usual stack: `--expose-gc` to force collection, `heapdump` for snapshots, `clinic.js` for diagnostics and `0x` for flame graphs. If I suspect a native add-on, I switch to Valgrind or AddressSanitizer.

### How long should a memory leak test run?

Match the production session. For backend services, 30 minutes to 4 hours is common; I start with 30 minutes and extend only if I see drift. For mobile apps, 10–30 minutes of real usage is usually enough because the OS kills the app quickly when memory climbs.

## References

- [Chrome DevTools: Fix memory problems](https://developer.chrome.com/docs/devtools/memory-problems) — heap snapshots, allocation timelines and detached DOM nodes.
- [Node.js `process.memoryUsage()`](https://nodejs.org/api/process.html#processmemoryusage) — RSS, `heapTotal`, `heapUsed`, external memory and `arrayBuffers` fields.
- [Node.js `v8.writeHeapSnapshot()`](https://nodejs.org/api/v8.html#v8writeheapsnapshotfilename) — programmatic heap snapshot generation.
- [Valgrind manual](https://valgrind.org/docs/manual/manual.html) — Memcheck for native and system-level leak analysis.
- [k6 v1.8.3 release notes](https://github.com/grafana/k6/releases/tag/v1.8.3) — load-generation version referenced in the automation notes.
- [Valgrind 3.28.0 release notes](https://valgrind.org/docs/manual/dist.news.html) — native-analysis version referenced in the automation notes.
