const siteDialog = document.querySelector('#site-dialog');
const siteForm = document.querySelector('#site-form');
const apps = document.querySelector('.apps');
const colors = ['#e7f3ff', '#f1e9fb', '#ffe7f0', '#ddf5ed', '#fff1cc'];
const symbols = ['◫', '⌁', '◌', '✦', '▣'];

function escapeHtml(value) {
  const span = document.createElement('span');
  span.textContent = value;
  return span.innerHTML;
}

function createCard(site, index) {
  const color = colors[index % colors.length];
  const symbol = symbols[index % symbols.length];
  const card = document.createElement('a');
  card.className = 'app-card custom-site';
  card.href = site.url;
  card.innerHTML = `<div class="icon" style="background:${color};color:#1766ae" aria-hidden="true">${symbol}</div><div><p class="category">${escapeHtml(site.category)}</p><h2>${escapeHtml(site.name)}</h2><p>${escapeHtml(site.description)}</p></div><span class="arrow" aria-hidden="true">→</span>`;
  return card;
}

async function loadCustomSites() {
  try {
    const response = await fetch('/api/sites');
    const { sites } = await response.json();
    sites.forEach((site, index) => apps.append(createCard(site, index)));
  } catch (_) {
    // Le hub reste utilisable même si les cartes personnalisées sont indisponibles.
  }
}

document.querySelector('#add-site-button').addEventListener('click', () => {
  siteForm.reset();
  document.querySelector('#site-error').textContent = '';
  siteDialog.showModal();
});

document.querySelector('.close-dialog').addEventListener('click', () => siteDialog.close());
document.querySelector('.cancel-dialog').addEventListener('click', () => siteDialog.close());

siteForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const error = document.querySelector('#site-error');
  error.textContent = '';
  const submit = siteForm.querySelector('[type="submit"]');
  submit.disabled = true;
  try {
    const response = await fetch('/api/sites', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Hub-Admin-Code': document.querySelector('#site-code').value },
      body: JSON.stringify({
        name: document.querySelector('#site-name').value,
        url: document.querySelector('#site-url').value,
        category: document.querySelector('#site-category').value,
        description: document.querySelector('#site-description').value
      })
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Impossible d’ajouter le site.');
    apps.append(createCard(result, apps.querySelectorAll('.custom-site').length));
    siteDialog.close();
  } catch (err) {
    error.textContent = err.message;
  } finally {
    submit.disabled = false;
  }
});

loadCustomSites();
