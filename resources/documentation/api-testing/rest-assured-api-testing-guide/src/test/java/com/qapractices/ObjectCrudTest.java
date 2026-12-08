package com.qapractices;

import static io.restassured.RestAssured.*;
import static io.restassured.module.jsv.JsonSchemaValidator.matchesJsonSchemaInClasspath;
import static org.hamcrest.Matchers.*;
import org.junit.jupiter.api.*;

@TestInstance(TestInstance.Lifecycle.PER_CLASS)
@TestMethodOrder(MethodOrderer.OrderAnnotation.class)
public class ObjectCrudTest {

    private String createdObjectId;

    @BeforeAll
    void setUp() {
        String baseUrl = System.getenv("API_BASE_URL");
        baseURI = baseUrl == null || baseUrl.isBlank() ? "https://api.restful-api.dev" : baseUrl;
    }

    @Test
    @Order(1)
    @DisplayName("Create object with POST")
    void createObject() {
        createdObjectId = given()
            .header("Content-Type", "application/json")
            .body("""
                {
                  "name": "QA Practices CRUD object",
                  "data": {
                    "year": 2026,
                    "price": 99.5,
                    "capacity": "256 GB"
                  }
                }
                """)
        .when()
            .post("/objects")
        .then()
            .statusCode(200)
            .body("id", notNullValue())
            .body("name", equalTo("QA Practices CRUD object"))
            .extract()
            .path("id");
    }

    @Test
    @Order(2)
    @DisplayName("Read created object with GET")
    void verifyObject() {
        given()
            .pathParam("id", createdObjectId)
        .when()
            .get("/objects/{id}")
        .then()
            .statusCode(200)
            .body("id", equalTo(createdObjectId))
            .body(matchesJsonSchemaInClasspath("schemas/object-schema.json"));
    }

    @Test
    @Order(3)
    @DisplayName("Replace object with PUT")
    void updateObject() {
        given()
            .header("Content-Type", "application/json")
            .pathParam("id", createdObjectId)
            .body("""
                {
                  "name": "QA Practices CRUD object updated",
                  "data": {
                    "year": 2026,
                    "price": 129.5,
                    "capacity": "512 GB"
                  }
                }
                """)
        .when()
            .put("/objects/{id}")
        .then()
            .statusCode(200)
            .body("name", equalTo("QA Practices CRUD object updated"))
            .body("data.capacity", equalTo("512 GB"));
    }

    @Test
    @Order(4)
    @DisplayName("Delete object with DELETE")
    void deleteObject() {
        given()
            .pathParam("id", createdObjectId)
        .when()
            .delete("/objects/{id}")
        .then()
            .statusCode(200)
            .body("message", containsString("has been deleted"));
    }

    @Test
    @Order(5)
    @DisplayName("Deleted object returns 404")
    void verifyDeletion() {
        given()
            .pathParam("id", createdObjectId)
        .when()
            .get("/objects/{id}")
        .then()
            .statusCode(404);
    }
}
