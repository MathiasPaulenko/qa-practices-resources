// Playwright 1.45 for .NET + NUnit — same login test, no Grid required.
// Requires: Microsoft.Playwright 1.45+, NUnit 4.x.
// After building, install browsers once per runner image:
//   pwsh bin/Debug/net8.0/playwright.ps1 install --with-deps
[Test]
public async Task PatientLoginPlaywright()
{
    using var playwright = await Playwright.CreateAsync();
    await using var browser = await playwright.Chromium.LaunchAsync(new()
    {
        Headless = true
    });
    var context = await browser.NewContextAsync(new()
    {
        ViewportSize = new ViewportSize { Width = 1920, Height = 1080 }
    });
    var page = await context.NewPageAsync();

    await page.GotoAsync("https://portal.medflow.example/login");
    await page.FillAsync("[data-testid='username']", "test.patient");
    await page.FillAsync("[data-testid='password']", "SecurePass123!");
    await page.ClickAsync("[data-testid='login-button']");

    await page.WaitForSelectorAsync("[data-testid='welcome-message']:has-text('Welcome')");
    var title = await page.TitleAsync();
    Assert.That(title, Does.Contain("Dashboard"));
}
