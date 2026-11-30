import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import Chip from './Chip';
import { colors } from './theme';

// Title, subtitle, upload button and the uploaded documents as chips.
export default function Header({ documents, onUpload, disabled }) {
  return (
    <View style={styles.header}>
      <Text style={styles.title}>AI Knowledge Assistant</Text>
      <Text style={styles.subtitle}>Ask about your documents, create and list tasks</Text>
      <Pressable
        style={({ pressed }) => [styles.upload, (disabled || pressed) && styles.dimmed]}
        onPress={onUpload}
        disabled={disabled}
      >
        <Ionicons name="cloud-upload-outline" size={16} color={colors.primary} />
        <Text style={styles.uploadText}>Upload PDF / TXT</Text>
      </Pressable>
      <View style={styles.chips}>
        {documents.length ? (
          documents.map((d) => <Chip key={d} label={d} icon="document-text-outline" />)
        ) : (
          <Text style={styles.empty}>No documents yet</Text>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  header: { paddingBottom: 8, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border },
  title: { fontSize: 20, fontWeight: '700', color: colors.text },
  subtitle: { fontSize: 13, color: colors.muted, marginTop: 2 },
  upload: {
    flexDirection: 'row', alignItems: 'center', alignSelf: 'flex-start', gap: 6, marginTop: 10,
    borderWidth: 1, borderColor: colors.primary, borderRadius: 16, paddingHorizontal: 12, paddingVertical: 6,
  },
  dimmed: { opacity: 0.5 },
  uploadText: { color: colors.primary, fontWeight: '600', fontSize: 14 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', marginTop: 2 },
  empty: { fontSize: 12, color: colors.muted, marginTop: 6 },
});
