import React, { useEffect, useState } from 'react';
import {
  View,
  ScrollView,
  StyleSheet,
  ActivityIndicator,
  Alert,
  Share,
} from 'react-native';
import { useRoute, useNavigation, RouteProp } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { Card, Text, Button, Chip, Divider } from 'react-native-paper';
import { RootStackParamList, Lead, api } from '../services/api';
import ResponseForm from '../components/ResponseForm';

type RouteProp = RouteProp<RootStackParamList, 'LeadDetail'>;
type NavigationProp = NativeStackNavigationProp<RootStackParamList>;

export default function LeadDetailScreen() {
  const route = useRoute<RouteProp>();
  const navigation = useNavigation<NavigationProp>();
  const { leadId } = route.params;
  
  const [lead, setLead] = useState<Lead | null>(null);
  const [loading, setLoading] = useState(true);
  const [responding, setResponding] = useState(false);

  useEffect(() => {
    loadLead();
  }, [leadId]);

  const loadLead = async () => {
    try {
      const data = await api.getLead(leadId);
      setLead(data);
      
      // Mark as viewed
      if (data.status === 'new') {
        await api.updateLeadStatus(leadId, 'viewed');
      }
    } catch (error) {
      console.error('Error loading lead:', error);
      Alert.alert('Error', 'Failed to load lead details');
    } finally {
      setLoading(false);
    }
  };

  const handleRespond = async (responseText: string, signature?: string) => {
    if (!lead) return;

    setResponding(true);
    try {
      const result = await api.respondToLead(leadId, {
        response_text: responseText,
        business_signature: signature,
      });

      if (result.success) {
        if (result.formatted_text) {
          // For copy/paste responses
          await Share.share({
            message: result.formatted_text,
          });
          Alert.alert('Success', 'Response formatted and ready to share');
        } else {
          Alert.alert('Success', 'Response sent successfully');
        }
        
        // Reload lead to update status
        loadLead();
      } else {
        Alert.alert('Error', result.message || 'Failed to send response');
      }
    } catch (error) {
      console.error('Error sending response:', error);
      Alert.alert('Error', 'Failed to send response');
    } finally {
      setResponding(false);
    }
  };

  const handleMarkNotLead = async () => {
    try {
      await api.submitFeedback(leadId, {
        is_correct_classification: false,
      });
      Alert.alert('Feedback Submitted', 'Thank you for your feedback');
      navigation.goBack();
    } catch (error) {
      console.error('Error submitting feedback:', error);
      Alert.alert('Error', 'Failed to submit feedback');
    }
  };

  if (loading || !lead) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" />
      </View>
    );
  }

  const getUrgencyColor = (urgency: string) => {
    switch (urgency) {
      case 'high':
        return '#d32f2f';
      case 'medium':
        return '#f57c00';
      default:
        return '#388e3c';
    }
  };

  return (
    <ScrollView style={styles.container}>
      <Card style={styles.card}>
        <Card.Content>
          <View style={styles.header}>
            <Text variant="headlineSmall" style={styles.title}>
              {lead.email_message?.subject || 'No subject'}
            </Text>
            <Chip
              style={[styles.urgencyChip, { backgroundColor: getUrgencyColor(lead.urgency) }]}
              textStyle={styles.urgencyText}
            >
              {lead.urgency.toUpperCase()}
            </Chip>
          </View>

          <View style={styles.metaRow}>
            <Text variant="bodyMedium">Score: {(lead.score * 100).toFixed(0)}%</Text>
            <Text variant="bodyMedium">Confidence: {(lead.confidence * 100).toFixed(0)}%</Text>
          </View>

          <Divider style={styles.divider} />

          <Text variant="titleMedium" style={styles.sectionTitle}>
            Summary
          </Text>
          <Text variant="bodyMedium" style={styles.summary}>
            {lead.summary}
          </Text>

          {lead.requested_items && lead.requested_items.length > 0 && (
            <>
              <Text variant="titleMedium" style={styles.sectionTitle}>
                Requested Items
              </Text>
              <View style={styles.itemsContainer}>
                {lead.requested_items.map((item, index) => (
                  <Chip key={index} style={styles.itemChip}>
                    {item}
                  </Chip>
                ))}
              </View>
            </>
          )}

          {lead.location && (
            <>
              <Text variant="titleMedium" style={styles.sectionTitle}>
                Location
              </Text>
              <Text variant="bodyMedium">📍 {lead.location}</Text>
            </>
          )}

          {lead.timeframe && (
            <>
              <Text variant="titleMedium" style={styles.sectionTitle}>
                Timeframe
              </Text>
              <Text variant="bodyMedium">⏰ {lead.timeframe}</Text>
            </>
          )}

          <Divider style={styles.divider} />

          <Text variant="titleMedium" style={styles.sectionTitle}>
            Original Message
          </Text>
          <Text variant="bodySmall" style={styles.sender}>
            From: {lead.email_message?.sender || 'Unknown'}
          </Text>
          <Text variant="bodyMedium" style={styles.body}>
            {lead.email_message?.body || 'No message body'}
          </Text>
        </Card.Content>
      </Card>

      <Card style={styles.card}>
        <Card.Content>
          <ResponseForm
            onSubmit={handleRespond}
            loading={responding}
            contactMethod={lead.contact_method_hint}
          />
        </Card.Content>
      </Card>

      <View style={styles.footer}>
        <Button
          mode="outlined"
          onPress={handleMarkNotLead}
          style={styles.footerButton}
        >
          Not a Lead
        </Button>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  centered: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  card: {
    margin: 8,
    elevation: 2,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 8,
  },
  title: {
    flex: 1,
    marginRight: 8,
  },
  urgencyChip: {
    height: 28,
  },
  urgencyText: {
    color: 'white',
    fontSize: 11,
    fontWeight: 'bold',
  },
  metaRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  divider: {
    marginVertical: 16,
  },
  sectionTitle: {
    marginTop: 8,
    marginBottom: 8,
    fontWeight: 'bold',
  },
  summary: {
    marginBottom: 8,
  },
  itemsContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginBottom: 8,
    gap: 4,
  },
  itemChip: {
    marginRight: 4,
    marginBottom: 4,
  },
  sender: {
    color: '#666',
    marginBottom: 4,
  },
  body: {
    marginTop: 8,
    lineHeight: 20,
  },
  footer: {
    padding: 16,
  },
  footerButton: {
    marginBottom: 8,
  },
});

