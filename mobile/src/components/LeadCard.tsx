import React from 'react';
import { StyleSheet, TouchableOpacity, View } from 'react-native';
import { Card, Text, Chip } from 'react-native-paper';
import { Lead } from '../services/api';

interface LeadCardProps {
  lead: Lead;
  onPress: () => void;
}

export default function LeadCard({ lead, onPress }: LeadCardProps) {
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

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  return (
    <TouchableOpacity onPress={onPress}>
      <Card style={styles.card}>
        <Card.Content>
          <View style={styles.header}>
            <Text variant="titleMedium" style={styles.title} numberOfLines={2}>
              {lead.email_message?.subject || 'No subject'}
            </Text>
            <Chip
              style={[styles.urgencyChip, { backgroundColor: getUrgencyColor(lead.urgency) }]}
              textStyle={styles.urgencyText}
            >
              {lead.urgency}
            </Chip>
          </View>
          
          <Text variant="bodyMedium" style={styles.summary} numberOfLines={2}>
            {lead.summary}
          </Text>
          
          {lead.requested_items && lead.requested_items.length > 0 && (
            <View style={styles.itemsContainer}>
              {lead.requested_items.slice(0, 3).map((item, index) => (
                <Chip key={index} style={styles.itemChip} textStyle={styles.itemText}>
                  {item}
                </Chip>
              ))}
            </View>
          )}
          
          <View style={styles.footer}>
            <Text variant="bodySmall" style={styles.meta}>
              Score: {(lead.score * 100).toFixed(0)}% • {formatDate(lead.created_at)}
            </Text>
            {lead.location && (
              <Text variant="bodySmall" style={styles.location}>
                📍 {lead.location}
              </Text>
            )}
          </View>
        </Card.Content>
      </Card>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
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
    height: 24,
  },
  urgencyText: {
    color: 'white',
    fontSize: 10,
    fontWeight: 'bold',
  },
  summary: {
    marginBottom: 8,
    color: '#666',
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
    height: 24,
  },
  itemText: {
    fontSize: 11,
  },
  footer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginTop: 4,
  },
  meta: {
    color: '#999',
  },
  location: {
    color: '#666',
  },
});

