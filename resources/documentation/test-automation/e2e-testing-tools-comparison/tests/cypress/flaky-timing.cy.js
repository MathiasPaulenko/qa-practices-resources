const URL = 'https://qapractices.com/playground/flaky-elements/timing/?seed=42';

function acceptCookies() {
  cy.get('body').then(($body) => {
    if ($body.find('#cookie-accept').length) cy.get('#cookie-accept').click();
  });
}

function completeRaceExercise() {
  cy.wrap(Array.from({ length: 8 })).each(() => {
    cy.get('#flaky-race-count').invoke('text').then((text) => {
      if (Number(text) < 2) {
        cy.get('#flaky-race-save').click();
        cy.get('#flaky-race-save').should('not.be.disabled');
      }
    });
  });
  cy.get('#flaky-race-count').should('have.text', '2');
  cy.get('#flaky-race-done').should('be.visible');
}

describe('seeded timing exercises', () => {
  it('resolves through final-state waits', () => {
    cy.visit(URL);
    cy.get('#playground-scenario-host').should('have.attr', 'data-client-ready', 'true');
    acceptCookies();

    completeRaceExercise();

    cy.get('#flaky-anim-show').click();
    cy.get('#flaky-anim-btn').should('have.attr', 'data-settled', 'true');
    cy.get('#flaky-anim-btn').click();
    cy.get('#flaky-anim-done').should('be.visible');

    cy.get('#flaky-cls-arm').click();
    cy.get('#flaky-cls-btn').should('have.attr', 'data-cls-phase', 'settled');
    cy.get('#flaky-cls-btn').click();

    cy.get('#flaky-debounce-input').type('query');
    cy.get('#flaky-debounce-results').should('be.visible');

    cy.get('#flaky-neg-submit').click();
    cy.get('#flaky-neg-state').should('have.attr', 'data-neg-phase', 'resolved');
  });
});
