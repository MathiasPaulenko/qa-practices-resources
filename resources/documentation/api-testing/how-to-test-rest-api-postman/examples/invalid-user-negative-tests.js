pm.test("Invalid email returns 422", function () {
    pm.response.to.have.status(422);
});

pm.test("Validation failure is machine-readable", function () {
    const body = pm.response.json();
    pm.expect(body.error.code).to.eql("INVALID_EMAIL");
    pm.expect(body.error.fields).to.include("email");
});
