const ALLOWED_SORTS = {
  newest: 'created_at DESC',
  total: 'total DESC',
  email: 'email ASC',
};

function resolveSort(key) {
  return ALLOWED_SORTS[key] || ALLOWED_SORTS.newest;
}

module.exports = { resolveSort };
