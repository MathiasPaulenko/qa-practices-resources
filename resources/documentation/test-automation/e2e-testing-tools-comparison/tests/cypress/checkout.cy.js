const URL = 'https://qapractices.com/playground/ecommerce-flow/catalog-cart/?seed=42';

function acceptCookies() {
  cy.get('body').then(($body) => {
    if ($body.find('#cookie-accept').length) cy.get('#cookie-accept').click();
  });
}

describe('seeded checkout', () => {
  it('recovers from a declined card', () => {
    cy.visit(URL);
    cy.get('#playground-scenario-host').should('have.attr', 'data-client-ready', 'true');
    cy.window().then((win) => win.localStorage.clear());
    cy.reload();
    cy.get('#playground-scenario-host').should('have.attr', 'data-client-ready', 'true');
    acceptCookies();

    cy.get('#shop-add-SKU-1001').click();
    cy.get('#shop-add-SKU-1002').click();
    cy.get('#shop-qty-SKU-1002').clear().type('2').blur();
    cy.get('#shop-coupon-input').type('QAP-FFEC');
    cy.get('#shop-coupon-apply').click();
    cy.get('#shop-cart').should('have.attr', 'data-cart-count', '3');
    cy.get('#shop-cart-totals').should('have.attr', 'data-subtotal-cents', '14150');
    cy.get('#shop-cart-totals').should('have.attr', 'data-total-cents', '12990');

    cy.reload();
    cy.get('#playground-scenario-host').should('have.attr', 'data-client-ready', 'true');
    cy.get('#shop-cart').should('have.attr', 'data-cart-count', '3');

    cy.get('#shop-checkout-button').click();
    cy.get('#shop-checkout').should('have.attr', 'data-step', 'shipping');
    cy.get('#shop-continue-payment').click();
    cy.get('#shop-shipping-errors').should('have.attr', 'data-error-count', '6');
    cy.get('#ship-full-name').type('Ada Lovelace');
    cy.get('#ship-email').type('ada@qaplayground.test');
    cy.get('#ship-address').type('12 Test Street');
    cy.get('#ship-city').type('Montevideo');
    cy.get('#ship-zip').type('11200');
    cy.get('#ship-country').select('UY');
    cy.get('#shop-continue-payment').click();
    cy.get('#shop-checkout').should('have.attr', 'data-step', 'payment');
    cy.get('#pay-card-name').type('Ada Lovelace');
    cy.get('#pay-card-number').type('4000 0000 0000 0002');
    cy.get('#pay-expiry').type('12/30');
    cy.get('#pay-cvc').type('123');
    cy.get('#shop-place-order').click();
    cy.get('#shop-payment-result').should('have.attr', 'data-result-code', 'card-declined');
    cy.get('#pay-card-number').clear().type('4242 4242 4242 4242');
    cy.get('#shop-place-order').click();
    cy.get('#shop-confirmation').should('have.attr', 'data-order-id', 'ORD-C9670970');
    cy.get('#shop-checkout').should('have.attr', 'data-total-cents', '12990');
  });
});
