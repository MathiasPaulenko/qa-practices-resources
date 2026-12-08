package com.qapractices;

import static io.restassured.RestAssured.*;
import static org.hamcrest.Matchers.*;
import java.io.File;
import org.junit.jupiter.api.*;

@TestInstance(TestInstance.Lifecycle.PER_CLASS)
public class FileTransferTest {

    @BeforeAll
    void setUp() {
        baseURI = "https://httpbin.org";
    }

    @Test
    @DisplayName("Upload file as multipart")
    void uploadFileAsMultipart() {
        File upload = new File("src/test/resources/test-upload.txt");

        given()
            .multiPart("file", upload)
        .when()
            .post("/post")
        .then()
            .statusCode(200)
            .body("files.file", containsString("hello from REST Assured"));
    }

    @Test
    @DisplayName("Download exact number of bytes")
    void downloadBytes() {
        byte[] fileContent = given()
        .when()
            .get("/bytes/64")
        .then()
            .statusCode(200)
            .extract()
            .asByteArray();

        Assertions.assertEquals(64, fileContent.length);
    }
}
