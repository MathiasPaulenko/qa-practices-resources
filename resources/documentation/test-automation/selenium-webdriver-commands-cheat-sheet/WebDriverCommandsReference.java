import java.io.File;
import java.io.IOException;
import java.time.Duration;
import java.util.Set;

import org.apache.commons.io.FileUtils;
import org.openqa.selenium.Alert;
import org.openqa.selenium.By;
import org.openqa.selenium.Cookie;
import org.openqa.selenium.Dimension;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.Keys;
import org.openqa.selenium.NoSuchElementException;
import org.openqa.selenium.OutputType;
import org.openqa.selenium.Point;
import org.openqa.selenium.TakesScreenshot;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.WindowType;
import org.openqa.selenium.interactions.Actions;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.FluentWait;
import org.openqa.selenium.support.ui.Select;
import org.openqa.selenium.support.ui.Wait;
import org.openqa.selenium.support.ui.WebDriverWait;

/**
 * Selenium WebDriver 4 command reference — companion to
 * https://qapractices.com/documentation/selenium-webdriver-commands-cheat-sheet/
 *
 * Not meant to be executed as-is: copy the block you need into your own
 * test/page object. Requires Selenium 4.x on Java 17+ (WebDriverWait takes
 * a Duration; implicitlyWait uses the Duration overload).
 *
 * Replace "https://staging.example.com" with your own staging URL.
 */
public class WebDriverCommandsReference {

    private final WebDriver driver;

    public WebDriverCommandsReference(WebDriver driver) {
        this.driver = driver;
    }

    // --- Browser Navigation ---------------------------------------------------

    void navigation() {
        driver.get("https://staging.example.com");            // Navigate to URL — placeholder, use your staging URL
        driver.navigate().to("https://staging.example.com");  // Navigate to URL (alternative)
        driver.navigate().back();                             // Go back
        driver.navigate().forward();                          // Go forward
        driver.navigate().refresh();                          // Refresh page
        driver.close();                                       // Close current window
        driver.quit();                                        // Close all windows and end session
    }

    // --- Element Locators -----------------------------------------------------

    void locators() {
        driver.findElement(By.id("elementId"));
        driver.findElement(By.name("elementName"));
        driver.findElement(By.className("className"));
        driver.findElement(By.tagName("div"));
        driver.findElement(By.linkText("Click Here"));
        driver.findElement(By.partialLinkText("Click"));
        driver.findElement(By.cssSelector("#container .item"));
        driver.findElement(By.xpath("//div[@class='item']"));
        driver.findElements(By.className("item"));            // Returns List<WebElement>
    }

    // --- Element Interaction --------------------------------------------------

    void interaction(WebElement element) {
        element.click();                                      // Click element
        element.submit();                                     // Submit form
        element.sendKeys("text");                             // Type text into input
        element.clear();                                      // Clear input field
        element.getAttribute("href");                         // Get attribute value
        element.getText();                                    // Get visible text
        element.getTagName();                                 // Get tag name
        element.isDisplayed();                                // Check if visible
        element.isEnabled();                                  // Check if enabled
        element.isSelected();                                 // Check if selected (checkbox/radio)
        element.getLocation();                                // Get location (x, y)
        element.getSize();                                    // Get size (width, height)
        element.getCssValue("color");                         // Get CSS property
    }

    // --- Dropdowns (Select) ---------------------------------------------------

    void dropdowns(WebElement element) {
        Select select = new Select(element);
        select.selectByVisibleText("Option 1");
        select.selectByValue("value1");
        select.selectByIndex(2);
        select.deselectAll();
        select.deselectByVisibleText("Option 1");
        select.deselectByValue("value1");
        select.deselectByIndex(2);
        select.getAllSelectedOptions();
        select.getFirstSelectedOption();
        select.getOptions();
        select.isMultiple();
    }

    // --- Waits ----------------------------------------------------------------

    void implicitWait() {
        driver.manage().timeouts().implicitlyWait(Duration.ofSeconds(10));
    }

    void explicitWait() {
        WebDriverWait wait = new WebDriverWait(driver, Duration.ofSeconds(10));
        wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("element")));
        wait.until(ExpectedConditions.elementToBeClickable(By.id("button")));
        wait.until(ExpectedConditions.presenceOfElementLocated(By.id("container")));
        wait.until(ExpectedConditions.textToBe(By.id("status"), "Ready"));
        wait.until(ExpectedConditions.titleContains("Dashboard"));
        wait.until(ExpectedConditions.urlContains("/dashboard"));
    }

    void fluentWait() {
        Wait<WebDriver> fluentWait = new FluentWait<>(driver)
            .withTimeout(Duration.ofSeconds(30))
            .pollingEvery(Duration.ofSeconds(5))
            .ignoring(NoSuchElementException.class);
    }

    // --- Alerts ---------------------------------------------------------------

    void alerts() {
        Alert alert = driver.switchTo().alert();
        alert.accept();                                       // Click OK
        alert.dismiss();                                      // Click Cancel
        alert.getText();                                      // Get alert text
        alert.sendKeys("text");                               // Type into prompt
    }

    // --- Windows and Tabs -----------------------------------------------------

    void windowsAndTabs() {
        String originalWindow = driver.getWindowHandle();
        Set<String> allWindows = driver.getWindowHandles();

        // Switch to a new window
        for (String handle : driver.getWindowHandles()) {
            if (!handle.equals(originalWindow)) {
                driver.switchTo().window(handle);
                break;
            }
        }

        driver.switchTo().window(originalWindow);             // Switch back
        driver.switchTo().newWindow(WindowType.TAB);          // Open new tab
        driver.switchTo().newWindow(WindowType.WINDOW);       // Open new window
    }

    // --- Frames and Iframes ---------------------------------------------------

    void frames(WebElement webElement) {
        driver.switchTo().frame("frameName");
        driver.switchTo().frame(0);                           // By index
        driver.switchTo().frame(webElement);                  // By element
        driver.switchTo().defaultContent();                   // Switch back to main page
        driver.switchTo().parentFrame();                      // Switch to parent frame
    }

    // --- Screenshots ----------------------------------------------------------

    void screenshots() throws IOException {
        File screenshot = ((TakesScreenshot) driver).getScreenshotAs(OutputType.FILE);
        FileUtils.copyFile(screenshot, new File("screenshot.png"));
    }

    // --- JavaScript Execution -------------------------------------------------

    void javascript(WebElement element) {
        JavascriptExecutor js = (JavascriptExecutor) driver;
        js.executeScript("window.scrollBy(0, 500)");
        js.executeScript("return document.title;");
        js.executeScript("arguments[0].scrollIntoView(true);", element);
        js.executeScript("arguments[0].click();", element);
    }

    // --- Browser Properties ---------------------------------------------------

    void browserProperties() {
        driver.getTitle();                                    // Get page title
        driver.getCurrentUrl();                               // Get current URL
        driver.getPageSource();                               // Get page source
        driver.manage().window().maximize();                  // Maximize window
        driver.manage().window().minimize();                  // Minimize window
        driver.manage().window().fullscreen();                // Fullscreen
        driver.manage().window().setSize(new Dimension(1024, 768));
        driver.manage().window().setPosition(new Point(0, 0));
        driver.manage().deleteAllCookies();                   // Delete all cookies
        driver.manage().addCookie(new Cookie("key", "value"));
        driver.manage().getCookieNamed("key");
    }

    // --- Action Builder (Mouse and Keyboard) ----------------------------------

    void actions(WebElement element, WebElement target, WebElement source) {
        Actions actions = new Actions(driver);
        actions.click(element).perform();
        actions.doubleClick(element).perform();
        actions.contextClick(element).perform();              // Right-click
        actions.clickAndHold(element).moveToElement(target).release().perform(); // Drag and drop
        actions.moveToElement(element).perform();             // Hover
        actions.keyDown(Keys.CONTROL).sendKeys("a").keyUp(Keys.CONTROL).perform();
        actions.dragAndDrop(source, target).perform();
    }
}
