pm.test("JSONPlaceholder accepts the write with 201", function () {
    pm.response.to.have.status(201);
    const created = pm.response.json();
    pm.expect(created.name).to.eql("Jane Doe");
    pm.expect(created.email).to.eql("jane@qapractices.test");
    pm.expect(created).to.have.property("id");
});

const created = pm.response.json();
pm.environment.set("jsonPlaceholderCreatedId", created.id);
