const expectedStatus = Number(pm.variables.get("expectedStatus"));
const expectedCode = pm.variables.get("expectedCode");

pm.test(`Status matches row expectation (${expectedStatus})`, function () {
    pm.response.to.have.status(expectedStatus);
});

const body = pm.response.json();

if (expectedStatus === 200) {
    pm.test("Updated user echoes the row data", function () {
        pm.expect(body.name).to.eql(pm.variables.get("ddName"));
        pm.expect(body.email).to.eql(pm.variables.get("ddEmail"));
        pm.expect(body.role).to.eql(pm.variables.get("ddRole"));
    });
} else {
    pm.test("Error response matches the row oracle", function () {
        pm.expect(body).to.have.property("error");
        pm.expect(body.error.code).to.eql(expectedCode);
    });
}
