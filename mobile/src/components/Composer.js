import { Pressable, StyleSheet, TextInput, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { colors } from './theme';

// Text input and send button.
export default function Composer({ value, onChange, onSend, disabled }) {
  const canSend = !disabled && value.trim().length > 0;
  return (
    <View style={styles.row}>
      <TextInput
        style={styles.input}
        value={value}
        onChangeText={onChange}
        placeholder="Ask a question or give a task..."
        placeholderTextColor={colors.muted}
        onSubmitEditing={() => canSend && onSend()}
      />
      <Pressable
        style={[styles.send, !canSend && styles.dimmed]}
        onPress={() => onSend()}
        disabled={!canSend}
        accessibilityLabel="Send"
      >
        <Ionicons name="send" size={18} color="#FFFFFF" />
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingTop: 8 },
  input: {
    flex: 1, borderWidth: 1, borderColor: colors.border, borderRadius: 20,
    paddingHorizontal: 14, paddingVertical: 9, fontSize: 15, color: colors.text,
  },
  send: {
    width: 40, height: 40, borderRadius: 20, backgroundColor: colors.primary,
    alignItems: 'center', justifyContent: 'center',
  },
  dimmed: { opacity: 0.4 },
});
