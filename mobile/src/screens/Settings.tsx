import React from 'react';
import { View, StyleSheet, ScrollView } from 'react-native';
import { Card, Text, List, Switch } from 'react-native-paper';
import { useNotifications } from '../services/notifications';

export default function SettingsScreen() {
  const { expoPushToken, registerForPushNotifications } = useNotifications();

  return (
    <ScrollView style={styles.container}>
      <Card style={styles.card}>
        <Card.Content>
          <Text variant="titleLarge" style={styles.sectionTitle}>
            Notifications
          </Text>
          
          <List.Item
            title="Push Notifications"
            description={
              expoPushToken
                ? 'Notifications enabled'
                : 'Tap to enable notifications'
            }
            right={() => (
              <Switch
                value={!!expoPushToken}
                onValueChange={(value) => {
                  if (value) {
                    registerForPushNotifications();
                  }
                }}
              />
            )}
          />

          {expoPushToken && (
            <Text variant="bodySmall" style={styles.tokenText}>
              Token: {expoPushToken.substring(0, 20)}...
            </Text>
          )}
        </Card.Content>
      </Card>

      <Card style={styles.card}>
        <Card.Content>
          <Text variant="titleLarge" style={styles.sectionTitle}>
            About
          </Text>
          <Text variant="bodyMedium">
            Lead Detection App v1.0.0
          </Text>
          <Text variant="bodySmall" style={styles.description}>
            Receive and respond to leads quickly from forwarded emails.
          </Text>
        </Card.Content>
      </Card>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  card: {
    margin: 8,
    elevation: 2,
  },
  sectionTitle: {
    marginBottom: 16,
    fontWeight: 'bold',
  },
  tokenText: {
    marginTop: 8,
    color: '#666',
    fontFamily: 'monospace',
  },
  description: {
    marginTop: 8,
    color: '#666',
  },
});

