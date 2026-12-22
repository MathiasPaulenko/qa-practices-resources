# Extract Selenium Locators from HTML — Companion

Files for the [AI Prompt: Extract Selenium Locators from HTML](https://qapractices.com/prompts/ai-prompt-generate-selenium-locators-from-html/) resource on QAPractices.com. Paste the prompt into an LLM with the example input, then diff the table it produces against the expected output here.

## Files

| File | What it is |
| --- | --- |
| `prompt.txt` | The prompt as plain text, ready to copy into any LLM |
| `example-input.html` | The login form markup used as Example Input — includes a dynamic id (`mat-button-17`) and a missing accessible name on the form, the two cases the prompt is built to flag |
| `LoginPage.java` | The Page Object the model should produce: `By.id` for the three inputs, a shallow `By.cssSelector` scoped by `#loginForm` for the submit button, `By.linkText` for the anchor |

## Requirements

- Java 17+
- Selenium WebDriver 4.x (`org.seleniumhq.selenium:selenium-java`)

## Notes

- `mat-button-17` is intentionally unstable — a good output must not use it and should recommend a `data-testid` instead.
- `LoginPage.java` stores `By` locators, not `WebElement` references, to avoid `StaleElementReferenceException` after SPA re-renders.
