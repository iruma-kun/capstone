const DB_NAME = 'fap-offline-db';
const STORE = 'visits';

function openDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => {
      if (!req.result.objectStoreNames.contains(STORE)) {
        req.result.createObjectStore(STORE);
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function queueVisit(visit) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readwrite');
    const store = tx.objectStore(STORE);
    const req = store.add(Object.assign({}, visit, { queued_at: Date.now() }));
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function pendingVisits() {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readonly');
    const store = tx.objectStore(STORE);
    const req = store.getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
}

async function clearPending() {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readwrite');
    tx.objectStore(STORE).clear();
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

async function syncNow(visits) {
  const items = visits || (await pendingVisits());
  const response = await fetch('/api/v1/sync/visits', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ visits: items }),
  });
  if (response.ok) {
    await clearPending();
  }
  return response;
}

window.FAPOffline = {
  queueVisit,
  pendingVisits,
  clearPending,
  syncNow,
  isOnline: () => navigator.onLine,
};

window.addEventListener('online', () => {
  window.FAPOffline.syncNow();
});

document.getElementById('sync-now')?.addEventListener('click', () => {
  window.FAPOffline.syncNow();
});

function updateBadge() {
  const badge = document.getElementById('sync-badge');
  const counter = document.getElementById('sync-pending-count');
  if (badge) {
    badge.textContent = window.FAPOffline.isOnline() ? 'online' : 'offline';
    badge.classList.toggle('badge-online', window.FAPOffline.isOnline());
    badge.classList.toggle('badge-offline', !window.FAPOffline.isOnline());
  }
  if (counter) {
    window.FAPOffline.pendingVisits().then((items) => {
      counter.textContent = String(items.length);
    });
  }
}

updateBadge();
window.addEventListener('online', updateBadge);
window.addEventListener('offline', updateBadge);
