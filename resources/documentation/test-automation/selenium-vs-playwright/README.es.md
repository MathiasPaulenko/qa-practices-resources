# Selenium vs Playwright — Kit Companion

Ejemplos ejecutables de la [guía Selenium vs Playwright: Guía de Decisión de MedFlow Health](https://qapractices.com/es/documentation/selenium-vs-playwright/) en QAPractices.com. El mismo test de login del portal de pacientes implementado en ambos frameworks, más los dos pipelines de CI de la guía.

## Archivos

| Archivo | Qué hace |
| --- | --- |
| `PatientLoginSelenium.cs` | Test Selenium 4.22 + NUnit que maneja Chrome a través de un hub de Selenium Grid 4, con `RemoteWebDriver` y un `WebDriverWait` explícito. Es el estado "antes". |
| `PatientLoginPlaywright.cs` | El mismo test en Playwright 1.45 para .NET: contexto de navegador aislado, locators con auto-waiting, sin salto por el Grid. Es el estado "después". |
| `selenium-legacy.yml` | Job de GitHub Actions que ejecuta la suite legacy de Selenium en un runner auto-hospedado — la guarda nocturna durante la migración. |
| `playwright-modern.yml` | Job de GitHub Actions que ejecuta la suite de Playwright con sharding matricial entre 4 workers en runners Windows auto-hospedados. |

## Requisitos

- .NET 8 SDK con NUnit 4.x
- Selenium.WebDriver 4.22+ y un hub de Selenium Grid 4 accesible para el test de Selenium
- Microsoft.Playwright 1.45+ para el test de Playwright
- Runner auto-hospedado con los navegadores de Playwright integrados en la imagen (`pwsh playwright.ps1 install --with-deps`) si tu red está aislada

## Uso

```bash
# Ejecuta la variante Selenium (requiere el hub del Grid activo)
dotnet test MedFlow.Selenium.Tests --filter Category=Legacy

# Ejecuta la variante Playwright con 4 workers de NUnit
dotnet test MedFlow.Playwright.Tests -- NUnit.NumberOfTestWorkers=4
```

Reemplaza `https://portal.medflow.example` y las credenciales por tu entorno de staging, y apunta `RemoteWebDriver` a tu propia URL de Grid.
