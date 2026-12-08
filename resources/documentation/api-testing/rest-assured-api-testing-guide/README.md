# REST Assured API Testing Guide Companion

Companion resource for the [REST Assured API Testing Guide](https://qapractices.com/documentation/rest-assured-api-testing-guide). It contains a Maven project with REST Assured 7.0.0, JUnit 6.1.3, Hamcrest 3.0, JSON schema validation, authentication examples, file transfer examples and a GitHub Actions workflow.

## Files

| File | Purpose |
|------|---------|
| `pom.xml` | Maven configuration with REST Assured 7.0.0, `json-path-gpath`, JUnit 6.1.3 and Hamcrest 3.0 |
| `src/test/java/com/qapractices/ObjectCrudTest.java` | Persistent CRUD lifecycle against restful-api.dev |
| `src/test/java/com/qapractices/AuthTest.java` | Authentication header examples using httpbin.org |
| `src/test/java/com/qapractices/FileTransferTest.java` | Multipart upload and binary download examples using httpbin.org |
| `src/test/resources/schemas/object-schema.json` | JSON Schema for the object response |
| `src/test/resources/test-upload.txt` | Small file used by the multipart upload test |
| `.github/workflows/api-tests.yml` | Example CI workflow that runs `mvn clean test` |

## Quick Start

```bash
mvn clean test
```

## Requirements

- Java 17+
- Maven 3.9+
- Internet access

## API behavior notes

The CRUD tests use `https://api.restful-api.dev`, a public practice API backed by a database. The object created by `POST /objects` can be read back, updated and deleted. In verification on 2026-12-03, the service returned `200` for create, update and delete rather than the often-assumed `201`/`204` pair. The tests assert the real behavior.

The authentication and file transfer tests use `https://httpbin.org`. They verify that REST Assured sends the correct headers and payloads; they do not validate a real identity provider.

For CI, point `API_BASE_URL` at your own staging environment or controlled mock instead of depending on a shared public API.

```bash
API_BASE_URL=https://api.restful-api.dev mvn clean test
```
