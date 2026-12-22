# Cheat Sheet de Comandos de Selenium WebDriver — Companion

Todos los bloques de código del [Cheat Sheet de Comandos de Selenium WebDriver](https://qapractices.com/es/documentation/selenium-webdriver-commands-cheat-sheet/) en QAPractices.com, organizados como una única clase de referencia compilable para pegarla en tu proyecto y tener autocompletado del IDE en cada comando.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `WebDriverCommandsReference.java` | Los 14 bloques de comandos del cheat sheet (navegación, locators, interacción, `Select`, waits implícitas/explícitas/fluent, alertas, ventanas y tabs, frames, screenshots, `JavascriptExecutor`, propiedades del navegador, `Actions`) como métodos agrupados por sección. |

## Requisitos

- Java 17+
- Selenium WebDriver 4.x (`org.seleniumhq.selenium:selenium-java`)
- `commons-io` para el snippet de screenshot con `FileUtils.copyFile`

## Uso

Es una clase de referencia, no un test ejecutable — inyecta tu instancia de `WebDriver` y copia el bloque que necesites:

```java
WebDriverCommandsReference ref = new WebDriverCommandsReference(driver);
```

- Las sobrecargas con `Duration` (`implicitlyWait(Duration)`, `WebDriverWait(driver, Duration)`) son la API de Selenium 4; en Selenium 3 aplican las firmas con `TimeUnit`.
- Reemplaza `https://staging.example.com` por tu propia URL de staging.
- El cheat sheet advierte contra apilar waits implícitas y explícitas — mira la sección de Esperas del artículo.
