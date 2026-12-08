package com.qapractices;

import static io.restassured.RestAssured.*;
import static org.hamcrest.Matchers.*;
import org.junit.jupiter.api.*;

@TestInstance(TestInstance.Lifecycle.PER_CLASS)
public class AuthTest {

    private static final String JWT_EXAMPLE = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c";

    @BeforeAll
    void setUp() {
        baseURI = "https://httpbin.org";
    }

    @Test
    @DisplayName("Basic Auth header is accepted")
    void basicAuthHeaderIsAccepted() {
        given()
            .auth().preemptive().basic("user", "pass")
        .when()
            .get("/basic-auth/user/pass")
        .then()
            .statusCode(200)
            .body("authenticated", equalTo(true))
            .body("user", equalTo("user"));
    }

    @Test
    @DisplayName("Bearer token header is sent")
    void bearerTokenHeaderIsSent() {
        given()
            .header("Authorization", "Bearer " + JWT_EXAMPLE)
        .when()
            .get("/bearer")
        .then()
            .statusCode(200)
            .body("authenticated", equalTo(true))
            .body("token", equalTo(JWT_EXAMPLE));
    }

    @Test
    @DisplayName("OAuth2 token is sent as Bearer")
    void oauth2TokenIsSentAsBearer() {
        given()
            .auth().oauth2(JWT_EXAMPLE)
        .when()
            .get("/bearer")
        .then()
            .statusCode(200)
            .body("authenticated", equalTo(true))
            .body("token", equalTo(JWT_EXAMPLE));
    }

    @Test
    @DisplayName("API key is sent as query parameter")
    void apiKeyIsSentAsQueryParameter() {
        given()
            .queryParam("api_key", "public-demo-key")
        .when()
            .get("/get")
        .then()
            .statusCode(200)
            .body("args.api_key", equalTo("public-demo-key"));
    }
}
