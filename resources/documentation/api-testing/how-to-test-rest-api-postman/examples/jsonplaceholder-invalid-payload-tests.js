pm.test("An invalid payload still returns 201", function () {
    pm.response.to.have.status(201);
    const created = pm.response.json();
    pm.expect(created.email).to.eql("invalid-email");
});
