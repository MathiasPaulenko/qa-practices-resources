// Selenium 4.22 + NUnit — login test through a Selenium Grid 4 hub.
// Requires: Selenium.WebDriver 4.22+, NUnit 4.x, a reachable Grid hub.
[Test]
public void PatientLoginSelenium()
{
    var options = new ChromeOptions();
    options.AddArgument("--headless=new");
    options.BrowserVersion = "124";

    using IWebDriver driver = new RemoteWebDriver(
        new Uri("http://grid.medflow.local:4444"), options);

    driver.Navigate().GoToUrl("https://portal.medflow.example/login");
    driver.FindElement(By.CssSelector("[data-testid='username']")).SendKeys("test.patient");
    driver.FindElement(By.CssSelector("[data-testid='password']")).SendKeys("SecurePass123!");
    driver.FindElement(By.CssSelector("[data-testid='login-button']")).Click();

    var wait = new WebDriverWait(driver, TimeSpan.FromSeconds(15));
    wait.Until(ExpectedConditions.TextToBePresentInElementLocated(
        By.CssSelector("[data-testid='welcome-message']"), "Welcome"));

    Assert.That(driver.Title, Does.Contain("Dashboard"));
}
