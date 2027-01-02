function normalizeInvoiceB(invoice) {
  const normalized = {
    id: String(invoice.id).trim(),
    customer: String(invoice.customer).trim().toLowerCase(),
    currency: String(invoice.currency).trim().toUpperCase(),
    total: Number(invoice.total || 0),
    tax: Number(invoice.tax || 0),
    status: invoice.status === 'paid' ? 'paid' : 'open',
  };
  normalized.grandTotal = normalized.total + normalized.tax;
  normalized.label = `${normalized.customer}:${normalized.id}:${normalized.currency}`;
  normalized.isHighValue = normalized.grandTotal >= 1000;
  normalized.isZeroTotal = normalized.grandTotal === 0;
  normalized.needsReview = normalized.isHighValue && normalized.status === 'open';
  normalized.searchIndex = [
    normalized.id,
    normalized.customer,
    normalized.currency,
    normalized.status,
    String(normalized.total),
    String(normalized.tax),
  ].join('|');
  normalized.auditLabel = [
    normalized.label,
    normalized.status,
    normalized.isHighValue ? 'high' : 'standard',
    normalized.needsReview ? 'review' : 'auto',
  ].join(':');
  return normalized;
}

module.exports = { normalizeInvoiceB };
