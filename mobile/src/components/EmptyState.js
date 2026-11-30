import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { colors } from './theme';

const EXAMPLE_PROMPTS = [
  'What is our annual leave policy?',
  'Create a task to review the leave policy tomorrow',
  'What is the current date and time?',
];

// Shown when there are no messages yet: tapping a prompt sends it.
export default function EmptyState({ onPick, disabled }) {
  return (
    <View style={styles.container}>
      <Ionicons name="chatbubbles-outline" size={36} color={colors.muted} />
      <Text style={styles.title}>Try asking</Text>
      {EXAMPLE_PROMPTS.map((p) => (
        <Pressable
          key={p}
          style={({ pressed }) => [styles.prompt, (pressed || disabled) && styles.dimmed]}
          onPress={() => onPick(p)}
          disabled={disabled}
        >
          <Text style={styles.promptText}>{p}</Text>
        </Pressable>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 16 },
  title: { fontSize: 15, fontWeight: '600', color: colors.text, marginTop: 8, marginBottom: 8 },
  prompt: {
    alignSelf: 'stretch', borderWidth: 1, borderColor: colors.border, borderRadius: 12,
    paddingHorizontal: 14, paddingVertical: 10, marginVertical: 4,
  },
  dimmed: { opacity: 0.5 },
  promptText: { color: colors.text, fontSize: 14 },
});
