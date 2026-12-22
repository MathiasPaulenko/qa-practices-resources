# Selenium WebDriver Commands Cheat Sheet — Companion

Every code block from the [Selenium WebDriver Commands Cheat Sheet](https://qapractices.com/documentation/selenium-webdriver-commands-cheat-sheet/) on QAPractices.com, organized as a single compilable reference class so you can paste it into your project and get IDE autocompletion on each command.

## Files

| File | What it is |
| --- | --- |
| `WebDriverCommandsReference.java` | All 14 command blocks from the cheat sheet (navigation, locators, interaction, `Select`, implicit/explicit/fluent waits, alerts, windows and tabs, frames, screenshots, `JavascriptExecutor`, browser properties, `Actions`) as methods grouped by section. |

## Requirements

- Java 17+
- Selenium WebDriver 4.x (`org.seleniumhq.selenium:selenium-java`)
- `commons-io` for the `FileUtils.copyFile` screenshot snippet

## Usage

This is a reference class, not a runnable test — inject your `WebDriver` instance and copy the block you need:

```java
WebDriverCommandsReference ref = new WebDriverCommandsReference(driver);
```

- `Duration`-based overloads (`implicitlyWait(Duration)`, `WebDriverWait(driver, Duration)`) are the Selenium 4 API; on Selenium 3 the `TimeUnit`-based signatures apply.
- Replace `https://staging.example.com` with your own staging URL.
- The cheat sheet itself warns against stacking implicit and explicit waits — see the Waits section of the article.
