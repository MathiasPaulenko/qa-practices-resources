pm.test("User created successfully", function () {
    pm.response.to.have.status(201);
    const created = pm.response.json();
    pm.expect(created.name).to.eql(pm.environment.get("newUserName"));
    pm.expect(created.email).to.eql(pm.environment.get("newUserEmail"));
    pm.expect(created.id).to.be.a("number");
});

const created = pm.response.json();
pm.environment.set("createdUserId", created.id);
