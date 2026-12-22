# Extraer Locators de Selenium desde HTML — Companion

Archivos del recurso [Prompt de IA: Extraer Locators de Selenium desde HTML](https://qapractices.com/es/prompts/ai-prompt-generate-selenium-locators-from-html/) en QAPractices.com. Pegá el prompt en un LLM con el input de ejemplo y compará la tabla que produce contra el output esperado de acá.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `prompt.txt` | El prompt en texto plano, listo para copiar en cualquier LLM |
| `example-input.html` | El markup del formulario de login usado como Ejemplo de Input — incluye un id dinámico (`mat-button-17`) y un form sin accessible name, los dos casos que el prompt está hecho para marcar |
| `LoginPage.java` | El Page Object que el modelo debería producir: `By.id` para los tres inputs, un `By.cssSelector` superficial acotado por `#loginForm` para el botón submit, `By.linkText` para el anchor |

## Requisitos

- Java 17+
- Selenium WebDriver 4.x (`org.seleniumhq.selenium:selenium-java`)

## Notas

- `mat-button-17` es inestable a propósito — un buen output no debe usarlo y tiene que recomendar un `data-testid`.
- `LoginPage.java` guarda locators `By`, no referencias `WebElement`, para evitar `StaleElementReferenceException` después de re-renders de SPA.
