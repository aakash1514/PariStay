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

// Standard React Native FormData upload. asset.uri is used exactly as returned by the picker.
// No Content-Type header is set, so the multipart boundary is added automatically.
// async so any error (including a synchronous throw) becomes a rejection the caller catches.
export async function uploadDocument(asset) {
  const form = new FormData();
  form.append('file', {
    uri: asset.uri,
    name: asset.name,
    type: asset.mimeType || mimeFromName(asset.name),
  });
  return request('/upload', { method: 'POST', body: form });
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
