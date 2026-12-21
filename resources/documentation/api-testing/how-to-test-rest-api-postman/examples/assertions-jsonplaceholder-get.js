pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});

pm.test("Response contains a user shape", function () {
    const user = pm.response.json();
    pm.expect(user).to.have.property("id");
    pm.expect(user).to.have.property("email");
    pm.expect(user.email).to.include("@");
});

pm.test("Content-Type is JSON", function () {
    pm.expect(pm.response.headers.get("Content-Type")).to.include("application/json");
});
