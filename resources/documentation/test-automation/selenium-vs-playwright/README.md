# Selenium vs Playwright — Companion Kit

Runnable examples from the [Selenium vs Playwright: MedFlow Health Team Decision Guide](https://qapractices.com/documentation/selenium-vs-playwright/) on QAPractices.com. The same patient-portal login test implemented in both frameworks, plus the two CI pipelines from the guide.

## Files

| File | What it does |
| --- | --- |
| `PatientLoginSelenium.cs` | Selenium 4.22 + NUnit test driving Chrome through a Selenium Grid 4 hub, with `RemoteWebDriver` and an explicit `WebDriverWait`. This is the "before" state. |
| `PatientLoginPlaywright.cs` | The identical test in Playwright 1.45 for .NET: isolated browser context, auto-waiting locators, no Grid hop. This is the "after" state. |
| `selenium-legacy.yml` | GitHub Actions job running the legacy Selenium suite on a self-hosted runner — the nightly guard during migration. |
| `playwright-modern.yml` | GitHub Actions job running the Playwright suite with matrix sharding across 4 workers on self-hosted Windows runners. |

## Requirements

- .NET 8 SDK with NUnit 4.x
- Selenium.WebDriver 4.22+ and a reachable Selenium Grid 4 hub for the Selenium test
- Microsoft.Playwright 1.45+ for the Playwright test
- Self-hosted runner with the Playwright browsers baked into the image (`pwsh playwright.ps1 install --with-deps`) if your network is isolated

## Usage

```bash
# Run the Selenium variant (requires the Grid hub up)
dotnet test MedFlow.Selenium.Tests --filter Category=Legacy

# Run the Playwright variant with 4 NUnit workers
dotnet test MedFlow.Playwright.Tests -- NUnit.NumberOfTestWorkers=4
```

Replace `https://portal.medflow.example` and the credentials with your staging environment, and point `RemoteWebDriver` at your own Grid URL.
