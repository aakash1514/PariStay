// Calls to the FastAPI backend.
const API_URL = process.env.EXPO_PUBLIC_API_URL;
const API_KEY = process.env.EXPO_PUBLIC_API_KEY || '';

// fetch() throws when the server cannot be reached; turn that into a clear message.
async function request(path, options = {}) {
  if (!API_URL) throw new Error('EXPO_PUBLIC_API_URL is not set in mobile/.env');
  let res;
  try {
    // Every request sends the shared API key (checked by the backend).
    res = await fetch(`${API_URL}${path}`, { ...options, headers: { ...options.headers, 'X-API-Key': API_KEY } });
  } catch {
    throw new Error(`Cannot reach the backend at ${API_URL}. Is the server running?`);
  }
  if (res.status === 401) throw new Error('Invalid API key. Check EXPO_PUBLIC_API_KEY.');
  if (res.status === 429) throw new Error('Too many requests, wait a minute and try again.');
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

export function uploadDocument(asset) {
  const form = new FormData();
  form.append('file', {
    uri: asset.uri,
    name: asset.name,
    type: asset.mimeType || 'application/octet-stream',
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
