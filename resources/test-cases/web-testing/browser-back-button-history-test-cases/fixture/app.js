const app = document.querySelector('#app');
const mode = document.documentElement.dataset.fixtureMode;
const scrollKey = () => `qap-scroll:${location.pathname}${location.search}${location.hash}`;
const storeScroll = () => sessionStorage.setItem(scrollKey(), String(window.scrollY));

function taskRows(params) {
  const status = params.get('status') || 'all';
  const assignee = params.get('assignee') || 'all';
  const tasks = [
    { id: 301, title: 'Back restores board state', status: 'open', assignee: 'me' },
    { id: 302, title: 'Close modal without rewriting history', status: 'done', assignee: 'team' },
  ];
  return tasks.filter((task) =>
    (status === 'all' || task.status === status) &&
    (assignee === 'all' || task.assignee === assignee),
  );
}

function renderDashboard(url) {
  const rows = taskRows(url.searchParams);
  app.innerHTML = `
    <h1 data-testid="dashboard-title">Dashboard</h1>
    <label>Status <select id="status-filter" aria-label="Status filter">
      <option value="all">all</option><option value="open">open</option><option value="done">done</option>
    </select></label>
    <label>Assignee <select id="assignee-filter" aria-label="Assignee filter">
      <option value="all">all</option><option value="me">me</option><option value="team">team</option>
    </select></label>
    <p data-testid="result-count">${rows.length} visible task(s)</p>
    <ul>${rows.map((task) => `<li><a data-nav data-testid="task-${task.id}" href="/projects/alpha/tasks/${task.id}">Task ${task.id}: ${task.title}</a></li>`).join('')}</ul>
    <div class="tall" data-testid="dashboard-scroll-block">Scroll filler: dashboard lower half</div>`;
  const status = document.querySelector('#status-filter');
  const assignee = document.querySelector('#assignee-filter');
  status.value = url.searchParams.get('status') || 'all';
  assignee.value = url.searchParams.get('assignee') || 'all';
  const updateFilters = () => {
    const next = new URL('/dashboard', window.location.origin);
    next.searchParams.set('status', status.value);
    next.searchParams.set('assignee', assignee.value);
    navigate(next.pathname + next.search);
  };
  status.addEventListener('change', updateFilters);
  assignee.addEventListener('change', updateFilters);
}

function renderBoard(url) {
  const view = url.searchParams.get('view') || 'list';
  document.querySelectorAll('.modal').forEach((modal) => modal.remove());
  app.innerHTML = `
    <h1 data-testid="board-title">Project Alpha — ${view} view</h1>
    <p data-testid="view-mode">view=${view}</p>
    <button id="new-task-open" type="button">New task</button>
    <a data-nav data-testid="task-card-301" href="/projects/alpha/tasks/301">Open task 301</a>
    <div class="tall">Board scroll filler</div>`;
  document.querySelector('#new-task-open').addEventListener('click', () => {
    const next = new URL(window.location.href);
    next.searchParams.set('modal', 'new-task');
    navigate(next.pathname + next.search);
  });
  if (url.searchParams.get('modal') === 'new-task') {
    const modal = document.createElement('div');
    modal.className = 'modal';
    modal.setAttribute('role', 'dialog');
    modal.setAttribute('aria-label', 'New task');
    modal.innerHTML = '<h2 data-testid="new-task-modal">New task</h2><button id="new-task-close" type="button">Close</button>';
    document.body.appendChild(modal);
    modal.querySelector('#new-task-close').addEventListener('click', () => {
      const next = new URL(window.location.href);
      next.searchParams.delete('modal');
      modal.remove();
      navigate(next.pathname + next.search, true);
    });
  }
}

function renderTask() {
  app.innerHTML = `
    <h1 data-testid="task-title">Task 301</h1>
    <p data-testid="task-detail">Acceptance: browser Back and Forward behave as one paired contract.</p>
    <a data-testid="external-doc-link" href="http://127.0.0.1:__PORT__/external">External API documentation</a>
    <div class="tall">Task detail scroll filler</div>`;
}

function renderSettings(url) {
  const saved = url.searchParams.get('saved') === 'true';
  app.innerHTML = `
    <h1 data-testid="settings-title">Account settings</h1>
    ${saved ? '<p class="flash" data-testid="settings-saved">Settings saved</p>' : ''}
    <form method="post" action="/settings/account" data-testid="settings-form">
      <label>Full name <input id="full-name" name="fullName" value="Ada Lovelace"></label>
      <button type="submit">Save settings</button>
    </form>
    <p><a href="#notifications" data-hash-tab>Notifications tab</a> · <a href="#security" data-hash-tab>Security tab</a></p>
    <section id="notifications"><h2>Notifications</h2><p>Notification preferences anchor.</p></section>
    <section id="security"><h2>Security</h2><p>Security preferences anchor.</p></section>`;
  const input = document.querySelector('#full-name');
  let dirty = false;
  const warn = (event) => {
    if (!dirty) return;
    event.preventDefault();
    event.returnValue = '';
  };
  input.addEventListener('input', () => {
    if (!dirty) window.addEventListener('beforeunload', warn);
    dirty = true;
  });
  input.addEventListener('change', () => {
    if (!input.value) {
      dirty = false;
      window.removeEventListener('beforeunload', warn);
    }
  });
  document.querySelectorAll('[data-hash-tab]').forEach((link) => {
    link.addEventListener('click', (event) => {
      event.preventDefault();
      history.replaceState({}, '', link.getAttribute('href'));
      document.querySelector(link.getAttribute('href'))?.scrollIntoView();
    });
  });
}

function render() {
  const url = new URL(window.location.href);
  document.body.dataset.route = url.pathname;
  if (url.pathname === '/dashboard') return renderDashboard(url);
  if (url.pathname === '/projects/alpha') return renderBoard(url);
  if (url.pathname === '/projects/alpha/tasks/301') return renderTask();
  if (url.pathname === '/settings/account') return renderSettings(url);
  app.innerHTML = '<h1 data-testid="not-found-title">Fixture route not found</h1>';
  return undefined;
}

function navigate(url, replace = false) {
  storeScroll();
  history[replace ? 'replaceState' : 'pushState']({}, '', url);
  render();
}

document.addEventListener('click', (event) => {
  const link = event.target.closest('a[data-nav]');
  if (!link) return;
  event.preventDefault();
  const target = new URL(link.href);
  navigate(target.pathname + target.search + target.hash);
});

window.addEventListener('popstate', () => {
  if (mode === 'broken') return;
  render();
  window.setTimeout(() => {
    const y = Number(sessionStorage.getItem(scrollKey()) || '0');
    if (y > 0) window.scrollTo(0, y);
  }, 0);
});

render();
