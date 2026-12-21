pm.test("Deleted user returns 404", function () {
    pm.response.to.have.status(404);
    const body = pm.response.json();
    pm.expect(body.error.code).to.eql("USER_NOT_FOUND");
});
