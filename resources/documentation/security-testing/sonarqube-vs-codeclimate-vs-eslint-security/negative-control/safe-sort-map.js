const ALLOWED_SORTS = new Map([
  ['newest', 'created_at DESC'],
  ['total', 'total DESC'],
  ['email', 'email ASC'],
]);

function resolveSort(key) {
  return ALLOWED_SORTS.get(key) || ALLOWED_SORTS.get('newest');
}

module.exports = { resolveSort };
