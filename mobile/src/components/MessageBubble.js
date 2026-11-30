import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';
import Markdown from 'react-native-markdown-display';
import Chip from './Chip';
import { colors } from './theme';

const TOOL_ICONS = {
  create_task: 'checkbox-outline',
  list_tasks: 'list-outline',
  get_current_datetime: 'time-outline',
};

// "handbook.pdf", page 1 -> "Handbook p.1"
function sourceLabel({ source, page }) {
  const name = source.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' ');
  return `${name.charAt(0).toUpperCase()}${name.slice(1)} p.${page}`;
}

// Turn a tool result (dict from the backend) into one short label.
function toolLabel({ tool, result }) {
  if (result && typeof result === 'object') {
    if (result.status === 'error') return `Error: ${result.error}`;
    if (tool === 'create_task' && result.task) {
      const { title, due_date: due } = result.task;
      return `Task created: ${title}${due ? `, due ${due}` : ''}`;
    }
    if (tool === 'list_tasks') {
      const n = result.count ?? result.tasks?.length ?? 0;
      return `${n} task${n === 1 ? '' : 's'}${result.due_date ? ` due ${result.due_date}` : ''}`;
    }
    if (tool === 'get_current_datetime') {
      const note = result.note ? ` (${result.note})` : '';
      return `${result.day} ${result.date}, ${result.time} ${result.timezone}${note}`;
    }
    return `${tool}: ${JSON.stringify(result)}`;
  }
  return `${tool}: ${result}`;
}

// One chat message. role: user | assistant | system | pending ("Thinking…" or "Uploading <name>…").
export default function MessageBubble({ message }) {
  const { role, text } = message;

  if (role === 'system') {
    return <Text style={styles.system}>{text}</Text>;
  }
  if (role === 'pending') {
    return (
      <View style={[styles.bubble, styles.assistant, styles.pending]}>
        <ActivityIndicator size="small" color={colors.muted} />
        <Text style={styles.pendingText}>{text}</Text>
      </View>
    );
  }
  if (role === 'user') {
    return (
      <View style={[styles.bubble, styles.user]}>
        <Text style={styles.userText}>{text}</Text>
      </View>
    );
  }

  const sources = message.sources || [];
  const toolResults = message.toolResults || [];
  return (
    <View style={[styles.bubble, styles.assistant]}>
      <Markdown style={markdownStyles}>{text || ''}</Markdown>
      {toolResults.length > 0 && (
        <View style={styles.chips}>
          {toolResults.map((t, i) => (
            <Chip
              key={i}
              label={toolLabel(t)}
              icon={TOOL_ICONS[t.tool] || 'construct-outline'}
              tone={t.result?.status === 'error' ? 'error' : 'default'}
            />
          ))}
        </View>
      )}
      {sources.length > 0 && (
        <>
          <Text style={styles.sectionLabel}>Sources</Text>
          <View style={styles.chips}>
            {sources.map((s) => (
              <Chip key={`${s.source}-${s.page}`} label={sourceLabel(s)} icon="document-text-outline" />
            ))}
          </View>
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  bubble: { borderRadius: 16, paddingHorizontal: 12, paddingVertical: 8, marginVertical: 4, maxWidth: '85%' },
  user: { alignSelf: 'flex-end', backgroundColor: colors.userBubble, borderBottomRightRadius: 4 },
  userText: { color: '#FFFFFF', fontSize: 15 },
  assistant: { alignSelf: 'flex-start', backgroundColor: colors.assistantBubble, borderBottomLeftRadius: 4 },
  pending: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingVertical: 10 },
  pendingText: { color: colors.muted, fontSize: 14 },
  system: {
    alignSelf: 'center', textAlign: 'center', fontSize: 12, color: colors.muted,
    marginVertical: 6, paddingHorizontal: 16,
  },
  chips: { flexDirection: 'row', flexWrap: 'wrap' },
  sectionLabel: { fontSize: 11, fontWeight: '600', color: colors.muted, marginTop: 8 },
});

const markdownStyles = {
  body: { color: colors.text, fontSize: 15 },
  paragraph: { marginTop: 0, marginBottom: 4 },
  bullet_list: { marginBottom: 4 },
  ordered_list: { marginBottom: 4 },
  code_inline: { backgroundColor: '#E5E7EB', borderRadius: 4 },
  fence: { backgroundColor: '#E5E7EB', borderRadius: 6, borderWidth: 0 },
  code_block: { backgroundColor: '#E5E7EB', borderRadius: 6, borderWidth: 0 },
};
