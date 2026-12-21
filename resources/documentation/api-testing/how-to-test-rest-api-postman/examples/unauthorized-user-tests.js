pm.test("Missing token returns 401", function () {
    pm.response.to.have.status(401);
});

pm.test("Auth failure explains the missing credential", function () {
    const body = pm.response.json();
    pm.expect(body.error.code).to.eql("UNAUTHORIZED");
});
