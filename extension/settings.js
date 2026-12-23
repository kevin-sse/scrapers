// IndexedDB, because it can hold a key that signs but can't be read back; chrome.storage can't.
const STORE = 'settings';

function open() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('job-scrapers', 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function run(mode, action) {
  const db = await open();
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE, mode);
      const request = action(tx.objectStore(STORE));
      tx.oncomplete = () => resolve(request.result);
      tx.onerror = tx.onabort = () => reject(tx.error);
    });
  } finally {
    db.close();
  }
}

/** {account: {key, email}, jobsSheetId}, or undefined before setup. */
export const loadSettings = () => run('readonly', store => store.get('google'));
export const saveSettings = value => run('readwrite', store => store.put(value, 'google'));
export const clearSettings = () => run('readwrite', store => store.delete('google'));
