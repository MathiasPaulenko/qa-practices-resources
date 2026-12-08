# Companion de la Guía de Testing con REST Assured

Recurso companion de la [Guía de Testing con REST Assured](https://qapractices.com/es/documentation/rest-assured-api-testing-guide). Incluye un proyecto Maven con REST Assured 7.0.0, JUnit 6.1.3, Hamcrest 3.0, validación de JSON Schema, ejemplos de autenticación, ejemplos de transferencia de archivos y un workflow de GitHub Actions.

## Archivos

| Archivo | Propósito |
|---------|-----------|
| `pom.xml` | Configuración Maven con REST Assured 7.0.0, `json-path-gpath`, JUnit 6.1.3 y Hamcrest 3.0 |
| `src/test/java/com/qapractices/ObjectCrudTest.java` | Ciclo CRUD persistente contra restful-api.dev |
| `src/test/java/com/qapractices/AuthTest.java` | Ejemplos de headers de autenticación con httpbin.org |
| `src/test/java/com/qapractices/FileTransferTest.java` | Ejemplos de upload multipart y download binario con httpbin.org |
| `src/test/resources/schemas/object-schema.json` | JSON Schema para la respuesta de objeto |
| `src/test/resources/test-upload.txt` | Archivo pequeño usado por la prueba de upload multipart |
| `.github/workflows/api-tests.yml` | Workflow de CI de ejemplo que ejecuta `mvn clean test` |

## Inicio Rápido

```bash
mvn clean test
```

## Requisitos

- Java 17+
- Maven 3.9+
- Acceso a internet

## Notas sobre el comportamiento de la API

Las pruebas CRUD usan `https://api.restful-api.dev`, una API pública de práctica respaldada por una base de datos. El objeto creado por `POST /objects` puede leerse, actualizarse y borrarse. En la verificación del 2026-12-03, el servicio devolvió `200` para crear, actualizar y borrar, en lugar de la combinación `201`/`204` que muchas guías asumen. Las pruebas verifican el comportamiento real.

Las pruebas de autenticación y transferencia de archivos usan `https://httpbin.org`. Verifican que REST Assured envíe los headers y payloads correctos; no validan un proveedor de identidad real.

Para CI, apunta `API_BASE_URL` a tu propio entorno de staging o a un mock controlado en lugar de depender de una API pública compartida.

```bash
API_BASE_URL=https://api.restful-api.dev mvn clean test
```
