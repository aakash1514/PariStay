// Calls to the FastAPI backend.
const API_URL = process.env.EXPO_PUBLIC_API_URL;

async function handle(res) {
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

export async function uploadDocument(asset) {
  const form = new FormData();
  form.append('file', {
    uri: asset.uri,
    name: asset.name,
    type: asset.mimeType || 'application/octet-stream',
  });
  return handle(await fetch(`${API_URL}/upload`, { method: 'POST', body: form }));
}

export async function listDocuments() {
  return handle(await fetch(`${API_URL}/documents`));
}

export async function sendMessage(message) {
  return handle(
    await fetch(`${API_URL}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message }),
    })
  );
}
