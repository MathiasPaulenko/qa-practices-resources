pm.test("The created id is not persisted", function () {
    pm.response.to.have.status(404);
});
