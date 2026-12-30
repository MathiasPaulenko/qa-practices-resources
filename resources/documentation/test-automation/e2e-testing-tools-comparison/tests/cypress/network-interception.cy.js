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

describe('network interception capability', () => {
  it('injects a 503 into the pass-through REST lane', () => {
    prepare();
    cy.intercept('GET', '**/playground/network/api/items*', {
      statusCode: 503,
      body: { status: 503, error: { code: 'injected-by-test' } }
    }).as('failedItems');
    prepare(`${URL}&injectable=1`);
    cy.get('#net-items-refresh').click();
    cy.wait('@failedItems');
    cy.get('#net-rest-crud').should('have.attr', 'data-last-request').and('include', '503');
  });
});
