// Calls to the FastAPI backend.
const API_URL = process.env.EXPO_PUBLIC_API_URL;
const API_KEY = process.env.EXPO_PUBLIC_API_KEY || '';

// fetch() throws when the server cannot be reached; keep the original error so the cause is visible.
async function request(path, options = {}) {
  if (!API_URL) throw new Error('EXPO_PUBLIC_API_URL is not set in mobile/.env');
  let res;
  try {
    // Every request sends the shared API key (checked by the backend).
    res = await fetch(`${API_URL}${path}`, { ...options, headers: { ...options.headers, 'X-API-Key': API_KEY } });
  } catch (e) {
    console.error(`Request to ${API_URL}${path} failed:`, e);
    throw new Error(`Network error: ${e?.message || String(e)}`);
  }
  if (res.status === 401) throw new Error('Invalid API key. Check EXPO_PUBLIC_API_KEY.');
  if (res.status === 429) throw new Error('Too many requests, wait a minute and try again.');
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

// The backend checks the extension, so send a matching MIME type when the picker gives none.
function mimeFromName(name) {
  const lower = (name || '').toLowerCase();
  if (lower.endsWith('.pdf')) return 'application/pdf';
  if (lower.endsWith('.txt')) return 'text/plain';
  return 'application/octet-stream';
}

// Upload uses XMLHttpRequest, which supports React Native FormData file parts ({ uri, name, type }).
// asset.uri is used exactly as returned by the picker. No Content-Type header is set,
// so the multipart boundary is added automatically.
export function uploadDocument(asset) {
  return new Promise((resolve, reject) => {
    if (!API_URL) {
      reject(new Error('EXPO_PUBLIC_API_URL is not set in mobile/.env'));
      return;
    }
    const url = `${API_URL}/upload`;
    const fail = (message, cause) => {
      console.error(`Request to ${url} failed:`, cause ?? message);
      reject(new Error(message));
    };
    try {
      const form = new FormData();
      form.append('file', {
        uri: asset.uri,
        name: asset.name,
        type: asset.mimeType || mimeFromName(asset.name),
      });

      const xhr = new XMLHttpRequest();
      xhr.open('POST', url);
      xhr.setRequestHeader('X-API-Key', API_KEY);
      // The first upload can be slow while the Render server wakes up.
      xhr.timeout = 120000;

      xhr.onload = () => {
        let data = {};
        try {
          data = JSON.parse(xhr.responseText);
        } catch {}
        if (xhr.status >= 200 && xhr.status < 300) resolve(data);
        else if (xhr.status === 401) fail('Invalid API key. Check EXPO_PUBLIC_API_KEY.');
        else if (xhr.status === 429) fail('Too many requests, wait a minute and try again.');
        else fail(data.detail || `Request failed (${xhr.status})`);
      };
      xhr.onerror = () => fail('Network error during upload');
      xhr.ontimeout = () => fail('Upload timed out after 120 seconds. The server may be starting up, try again.');

      xhr.send(form);
    } catch (e) {
      fail(`Network error during upload: ${e?.message || String(e)}`, e);
    }
  });
}

export function listDocuments() {
  return request('/documents');
}

export function sendMessage(message) {
  return request('/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  });
}
