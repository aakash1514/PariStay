import { useEffect, useRef, useState } from 'react';
import { FlatList, KeyboardAvoidingView, StyleSheet } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { StatusBar } from 'expo-status-bar';
import * as DocumentPicker from 'expo-document-picker';
import { listDocuments, sendMessage, uploadDocument } from './src/api';
import Composer from './src/components/Composer';
import EmptyState from './src/components/EmptyState';
import Header from './src/components/Header';
import MessageBubble from './src/components/MessageBubble';
import { colors } from './src/components/theme';

export default function App() {
  const [documents, setDocuments] = useState([]);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  // Text of the temporary bubble shown while waiting ("Thinking…" or "Uploading <name>…"), or null.
  const [pending, setPending] = useState(null);
  const listRef = useRef(null);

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
      const asset = result.assets[0];
      setPending(`Uploading ${asset.name}…`);
      const res = await uploadDocument(asset);
      addMessage({ role: 'system', text: `Uploaded ${res.filename} (${res.chunks} chunks)` });
      const d = await listDocuments();
      setDocuments(d.documents);
    } catch (e) {
      addMessage({ role: 'system', text: `Upload failed: ${e.message}` });
    } finally {
      setPending(null);
      setBusy(false);
    }
  }

  async function onSend(textToSend = input) {
    const text = textToSend.trim();
    if (!text || busy) return;
    setInput('');
    addMessage({ role: 'user', text });
    setBusy(true);
    setPending('Thinking…');
    try {
      const res = await sendMessage(text);
      addMessage({ role: 'assistant', text: res.answer, sources: res.sources, tools: res.tools_used, toolResults: res.tool_results });
    } catch (e) {
      addMessage({ role: 'system', text: `Error: ${e.message}` });
    } finally {
      setPending(null);
      setBusy(false);
    }
  }

  const items = pending ? [...messages, { id: 'pending', role: 'pending', text: pending }] : messages;

  return (
    // Safe area: keeps the header below the status bar and the input above the Android navigation bar
    // (Android apps are edge-to-edge). behavior="padding" on both platforms: with edge-to-edge the
    // Android window no longer resizes for the keyboard, so without it the input stays under the keyboard.
    <SafeAreaProvider>
      <SafeAreaView style={styles.safeArea} edges={['top', 'bottom']}>
        <KeyboardAvoidingView style={styles.container} behavior="padding">
          <StatusBar style="dark" />
          <Header documents={documents} onUpload={pickAndUpload} disabled={busy} />

          {items.length === 0 ? (
            <EmptyState onPick={onSend} disabled={busy} />
          ) : (
            <FlatList
              ref={listRef}
              style={styles.list}
              contentContainerStyle={styles.listContent}
              data={items}
              keyExtractor={(m) => m.id}
              renderItem={({ item }) => <MessageBubble message={item} />}
              // Auto-scroll to the newest message whenever the content grows (new message, keyboard, etc.).
              onContentSizeChange={() => listRef.current?.scrollToEnd({ animated: true })}
              keyboardShouldPersistTaps="handled"
            />
          )}

          <Composer value={input} onChange={setInput} onSend={onSend} disabled={busy} />
        </KeyboardAvoidingView>
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: colors.background },
  container: { flex: 1, paddingTop: 12, paddingHorizontal: 12, paddingBottom: 12, backgroundColor: colors.background },
  list: { flex: 1 },
  listContent: { paddingVertical: 8 },
});
