pm.test("JSONPlaceholder has no login endpoint", function () {
    pm.response.to.have.status(404);
});
