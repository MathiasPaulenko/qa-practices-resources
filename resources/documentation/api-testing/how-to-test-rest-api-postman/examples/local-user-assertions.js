const userSchema = {
    type: "object",
    required: ["id", "name", "email", "role"],
    properties: {
        id: { type: "integer" },
        name: { type: "string", minLength: 1 },
        email: { type: "string", pattern: "^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$" },
        role: { enum: ["admin", "member", "viewer"] }
    },
    additionalProperties: false
};

pm.test("Authenticated user returns 200", function () {
    pm.response.to.have.status(200);
});

pm.test("Response matches the user schema", function () {
    pm.response.to.have.jsonSchema(userSchema);
});

pm.test("Content-Type is JSON", function () {
    pm.expect(pm.response.headers.get("Content-Type")).to.include("application/json");
});

pm.test("Local response stays below the 500ms practice budget", function () {
    pm.expect(pm.response.responseTime).to.be.below(500);
});
