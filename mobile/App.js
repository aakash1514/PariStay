import { useEffect, useState } from 'react';
import {
  ActivityIndicator, Button, FlatList, KeyboardAvoidingView, Platform,
  StyleSheet, Text, TextInput, View,
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import * as DocumentPicker from 'expo-document-picker';
import { listDocuments, sendMessage, uploadDocument } from './src/api';

// Turn a tool result (dict from the backend) into one short line of text.
function formatToolResult({ tool, result }) {
  if (result && typeof result === 'object') {
    if (result.status === 'error') return `${tool} → Error: ${result.error}`;
    if (tool === 'create_task' && result.task) {
      const { title, due_date: due } = result.task;
      return `${tool} → ${title}${due ? `, due ${due}` : ''}`;
    }
    if (tool === 'get_current_datetime') {
      const note = result.note ? ` (${result.note})` : '';
      return `${tool} → ${result.day} ${result.date}, ${result.time} ${result.timezone}${note}`;
    }
    return `${tool} → ${JSON.stringify(result)}`;
  }
  return `${tool} → ${result}`;
}

export default function App() {
  const [documents, setDocuments] = useState([]);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);

  const addMessage = (msg) => setMessages((prev) => [...prev, { id: String(Date.now() + Math.random()), ...msg }]);

  useEffect(() => {
    listDocuments()
      .then((d) => setDocuments(d.documents))
      .catch((e) => addMessage({ role: 'system', text: `Error: ${e.message}` }));
  }, []);

  async function pickAndUpload() {
    setBusy(true);
    try {
      const result = await DocumentPicker.getDocumentAsync({
        type: ['application/pdf', 'text/plain'],
        copyToCacheDirectory: true,
      });
      if (result.canceled) return;
      const res = await uploadDocument(result.assets[0]);
      addMessage({ role: 'system', text: `Uploaded ${res.filename} (${res.chunks} chunks)` });
      const d = await listDocuments();
      setDocuments(d.documents);
    } catch (e) {
      addMessage({ role: 'system', text: `Upload failed: ${e.message}` });
    } finally {
      setBusy(false);
    }
  }

  async function onSend() {
    const text = input.trim();
    if (!text) return;
    setInput('');
    addMessage({ role: 'user', text });
    setBusy(true);
    try {
      const res = await sendMessage(text);
      addMessage({ role: 'assistant', text: res.answer, sources: res.sources, tools: res.tools_used, toolResults: res.tool_results });
    } catch (e) {
      addMessage({ role: 'system', text: `Error: ${e.message}` });
    } finally {
      setBusy(false);
    }
  }

  const renderItem = ({ item }) => (
    <View style={[styles.bubble, styles[item.role]]}>
      <Text>{item.text}</Text>
      {item.tools?.length > 0 && <Text style={styles.meta}>Tools used: {item.tools.join(', ')}</Text>}
      {item.toolResults?.map((t, i) => (
        <Text key={i} style={styles.meta}>{formatToolResult(t)}</Text>
      ))}
      {item.sources?.length > 0 && (
        <Text style={styles.meta}>Sources: {item.sources.map((s) => `${s.source} (p.${s.page})`).join(', ')}</Text>
      )}
    </View>
  );

  return (
    <KeyboardAvoidingView style={styles.container} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <StatusBar style="dark" />
      <Text style={styles.title}>AI Knowledge Assistant</Text>
      <Button title="Upload PDF / TXT" onPress={pickAndUpload} disabled={busy} />
      <Text style={styles.meta}>Documents: {documents.length ? documents.join(', ') : 'none yet'}</Text>

      <FlatList style={styles.list} data={messages} keyExtractor={(m) => m.id} renderItem={renderItem} />

      {busy && <ActivityIndicator />}
      <View style={styles.row}>
        <TextInput
          style={styles.input}
          value={input}
          onChangeText={setInput}
          placeholder="Ask a question or give a task..."
          onSubmitEditing={onSend}
        />
        <Button title="Send" onPress={onSend} disabled={busy || !input.trim()} />
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, paddingTop: 50, paddingHorizontal: 12, paddingBottom: 12, backgroundColor: '#fff' },
  title: { fontSize: 20, fontWeight: '600', marginBottom: 8 },
  list: { flex: 1, marginVertical: 8 },
  bubble: { padding: 10, borderRadius: 8, marginVertical: 4, maxWidth: '90%' },
  user: { alignSelf: 'flex-end', backgroundColor: '#DCF2FF' },
  assistant: { alignSelf: 'flex-start', backgroundColor: '#F1F1F1' },
  system: { alignSelf: 'center', backgroundColor: '#FFF6D6' },
  meta: { fontSize: 12, color: '#555', marginTop: 4 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  input: { flex: 1, borderWidth: 1, borderColor: '#ccc', borderRadius: 8, paddingHorizontal: 10, paddingVertical: 8 },
});
