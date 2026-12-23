// steps/paymentSteps.js
const { Given, When, Then } = require('@cucumber/cucumber');
const axios = require('axios');
const { expect } = require('@playwright/test');

const API_BASE = process.env.API_BASE_URL || 'https://api.qa.local';
const CARD = { number: '4242424242424242', exp: '12/30', cvc: '123' };

Given('a registered user is logged in', async function () {
  await this.createAuthenticatedUser();
});

When('the user proceeds to checkout with a valid credit card', async function () {
  this.response = await axios.post(`${API_BASE}/payments`, {
    method: 'card', card: CARD
  }, { headers: { Authorization: this.user.token } });
});

When('the user proceeds to checkout with PayPal', async function () {
  this.response = await axios.post(`${API_BASE}/payments`, {
    method: 'paypal'
  }, { headers: { Authorization: this.user.token } });
});

Then('the payment should be processed successfully', async function () {
  expect(this.response.status).toBe(200);
});

Then('the order confirmation should be displayed', async function () {
  expect(this.response.data.confirmation).toBeTruthy();
});
