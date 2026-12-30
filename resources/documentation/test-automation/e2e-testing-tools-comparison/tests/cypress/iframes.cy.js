const URL = 'https://qapractices.com/playground/iframes/multiple/?seed=42';

function frameBody(selector) {
  cy.get(selector).should(($iframe) => {
    const frameWindow = $iframe[0].contentWindow;
    expect(frameWindow.location.href).to.include('pay-field.html');
    expect(frameWindow.document.readyState).to.eq('complete');
  });
  return cy.get(selector).its('0.contentDocument.body').should('not.be.empty').then(cy.wrap);
}

describe('payment form split across sibling frames', () => {
  it('fills fields inside frames selected by stable attributes', () => {
    cy.visit(URL);
    cy.get('#playground-scenario-host[data-client-ready=true]').should('exist');
    cy.get('body').then(($body) => {
      if ($body.find('#cookie-accept').length) cy.get('#cookie-accept').click();
    });

    cy.get('#payment-form iframe').should('have.length', 4);
    frameBody('iframe[data-frame-field="number"]').find('#number-input').type('4242424242424242');
    frameBody('iframe[data-frame-field="expiry"]').find('#expiry-input').type('1230');
    frameBody('iframe[data-frame-field="cvc"]').find('#cvc-input').type('123');
    cy.get('#payment-form').should('have.attr', 'data-number-valid', 'true');
    cy.get('#payment-form').should('have.attr', 'data-expiry-valid', 'true');
    cy.get('#payment-form').should('have.attr', 'data-cvc-valid', 'true');
    cy.get('#payment-name-input').type('Ada Lovelace');
    cy.get('#payment-pay-button').click();
    cy.get('#payment-result').should('have.attr', 'data-state', 'paid');
  });
});
