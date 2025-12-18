import React from 'react';
import { View, StyleSheet, ScrollView } from 'react-native';
import { Chip, Text } from 'react-native-paper';

interface QuickReplyProps {
  replies: string[];
  onSelect: (text: string) => void;
  style?: any;
}

export default function QuickReply({
  replies,
  onSelect,
  style,
}: QuickReplyProps) {
  return (
    <View style={[styles.container, style]}>
      <Text variant="bodySmall" style={styles.label}>
        Quick Replies:
      </Text>
      <ScrollView horizontal showsHorizontalScrollIndicator={false}>
        <View style={styles.chipContainer}>
          {replies.map((reply, index) => (
            <Chip
              key={index}
              onPress={() => onSelect(reply)}
              style={styles.chip}
              mode="outlined"
            >
              {reply.substring(0, 40)}...
            </Chip>
          ))}
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    marginBottom: 8,
  },
  label: {
    marginBottom: 8,
    color: '#666',
  },
  chipContainer: {
    flexDirection: 'row',
    gap: 8,
  },
  chip: {
    marginRight: 8,
  },
});

