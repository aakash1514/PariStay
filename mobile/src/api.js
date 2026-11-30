// Calls to the FastAPI backend.
import { File, Paths } from 'expo-file-system';
import { fetch as expoFetch } from 'expo/fetch';

const API_URL = process.env.EXPO_PUBLIC_API_URL;
const API_KEY = process.env.EXPO_PUBLIC_API_KEY || '';

// fetch() throws when the server cannot be reached; keep the original error so the cause is visible.
async function request(path, options = {}, fetchFn = fetch) {
  if (!API_URL) throw new Error('EXPO_PUBLIC_API_URL is not set in mobile/.env');
  let res;
  try {
    // Every request sends the shared API key (checked by the backend).
    res = await fetchFn(`${API_URL}${path}`, { ...options, headers: { ...options.headers, 'X-API-Key': API_KEY } });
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

// Uploads a picked document using the expo-file-system File class with FormData and expo/fetch,
// as in the Expo SDK 58 docs. No Content-Type header is set, so the multipart boundary is added automatically.
export function uploadDocument(asset) {
  let file = new File(asset.uri);
  // The backend checks the extension, so make sure the uploaded file name matches the picked name (.pdf/.txt).
  if (file.name !== asset.name) {
    const named = new File(Paths.cache, asset.name);
    if (named.exists) named.delete();
    file.copy(named);
    file = named;
  }
  const form = new FormData();
  form.append('file', file);
  return request('/upload', { method: 'POST', body: form }, expoFetch);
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
