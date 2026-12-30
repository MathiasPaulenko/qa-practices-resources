const URL = 'https://qapractices.com/playground/network/rest-crud/?seed=42';

function prepare(url = URL) {
  cy.visit(url);
  cy.get('#playground-scenario-host[data-client-ready=true]').should('exist');
  cy.get('body').then(($body) => {
    if ($body.find('#cookie-accept').length) cy.get('#cookie-accept').click();
  });
  cy.get('#net-rest-crud').should('have.attr', 'data-sw-state', 'active');
  cy.get('#net-rest-crud').then(($el) => {
    if ($el.attr('data-sw-lifecycle') === 'uncontrolled-reload-required') {
      cy.get('#net-reload-controlled').click();
      cy.get('#net-rest-crud').should('have.attr', 'data-sw-lifecycle', 'controlled');
    }
  });
}

describe('seeded REST CRUD traffic', () => {
  it('observes the deterministic collection contract', () => {
    prepare();
    cy.get('#net-items-refresh').click();
    cy.get('#net-rest-crud').should('have.attr', 'data-items-count', '23');
    cy.get('#net-rest-crud').should('have.attr', 'data-pending-requests', '0');
  });
});
