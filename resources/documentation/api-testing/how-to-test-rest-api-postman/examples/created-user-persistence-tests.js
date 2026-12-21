pm.test("Created user can be read back", function () {
    pm.response.to.have.status(200);
    const user = pm.response.json();
    pm.expect(user.id).to.eql(Number(pm.environment.get("createdUserId")));
    pm.expect(user.email).to.eql(pm.environment.get("newUserEmail"));
});
