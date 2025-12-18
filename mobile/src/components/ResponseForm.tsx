import React, { useState } from 'react';
import { View, StyleSheet, Alert } from 'react-native';
import { TextInput, Button, Text } from 'react-native-paper';
import QuickReply from './QuickReply';

interface ResponseFormProps {
  onSubmit: (responseText: string, signature?: string) => void;
  loading?: boolean;
  contactMethod?: string;
}

const QUICK_REPLIES = [
  "Hi! I'd be happy to help with that. When would be a good time to discuss?",
  "Thanks for reaching out! I'm available to assist. What's your timeline?",
  "I can help with that! Let me know what you're looking for specifically.",
];

export default function ResponseForm({
  onSubmit,
  loading = false,
  contactMethod,
}: ResponseFormProps) {
  const [responseText, setResponseText] = useState('');
  const [signature, setSignature] = useState('');

  const handleQuickReply = (text: string) => {
    setResponseText(text);
  };

  const handleSubmit = () => {
    if (!responseText.trim()) {
      Alert.alert('Error', 'Please enter a response');
      return;
    }

    onSubmit(responseText, signature || undefined);
    setResponseText('');
  };

  const isCommentOnly = contactMethod === 'comment_only';

  return (
    <View style={styles.container}>
      <Text variant="titleMedium" style={styles.title}>
        {isCommentOnly ? 'Response (Copy/Paste)' : 'Send Response'}
      </Text>

      <QuickReply
        replies={QUICK_REPLIES}
        onSelect={handleQuickReply}
        style={styles.quickReplies}
      />

      <TextInput
        label="Your Response"
        value={responseText}
        onChangeText={setResponseText}
        multiline
        numberOfLines={6}
        mode="outlined"
        style={styles.textInput}
        disabled={loading}
      />

      <TextInput
        label="Business Signature (Optional)"
        value={signature}
        onChangeText={setSignature}
        multiline
        numberOfLines={3}
        mode="outlined"
        style={styles.textInput}
        disabled={loading}
        placeholder="Your Name\nYour Business\nPhone: 555-1234"
      />

      {isCommentOnly && (
        <Text variant="bodySmall" style={styles.hint}>
          This response will be formatted for copy/paste. Tap "Send Response" to view the formatted text.
        </Text>
      )}

      <Button
        mode="contained"
        onPress={handleSubmit}
        loading={loading}
        disabled={loading || !responseText.trim()}
        style={styles.submitButton}
      >
        {isCommentOnly ? 'Format Response' : 'Send Response'}
      </Button>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    padding: 8,
  },
  title: {
    marginBottom: 16,
    fontWeight: 'bold',
  },
  quickReplies: {
    marginBottom: 16,
  },
  textInput: {
    marginBottom: 16,
  },
  hint: {
    marginBottom: 16,
    color: '#666',
    fontStyle: 'italic',
  },
  submitButton: {
    marginTop: 8,
  },
});

