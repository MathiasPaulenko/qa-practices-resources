pm.test("Login returns a reusable token", function () {
    pm.response.to.have.status(200);
    const responseData = pm.response.json();
    pm.expect(responseData.token).to.eql("qatoken-admin-001");
    pm.expect(responseData.user.email).to.eql("admin@qapractices.test");
});

const responseData = pm.response.json();
pm.environment.set("authToken", responseData.token);
pm.environment.set("userId", responseData.user.id);
