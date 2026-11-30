import { StyleSheet, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { colors } from './theme';

// Small rounded label with an optional icon.
export default function Chip({ label, icon, tone = 'default' }) {
  const isError = tone === 'error';
  const color = isError ? colors.error : colors.chipText;
  return (
    <View style={[styles.chip, isError && styles.errorChip]}>
      {icon && <Ionicons name={icon} size={13} color={color} style={styles.icon} />}
      <Text style={[styles.label, { color }]} numberOfLines={2}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  chip: {
    flexDirection: 'row', alignItems: 'center', alignSelf: 'flex-start', maxWidth: '100%',
    backgroundColor: colors.chip, borderRadius: 12, paddingHorizontal: 8, paddingVertical: 4,
    marginRight: 6, marginTop: 6,
  },
  errorChip: { backgroundColor: colors.errorChip },
  icon: { marginRight: 4 },
  label: { fontSize: 12, flexShrink: 1 },
});
