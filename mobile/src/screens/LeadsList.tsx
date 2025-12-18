import React, { useEffect, useState } from 'react';
import {
  View,
  FlatList,
  RefreshControl,
  ActivityIndicator,
  StyleSheet,
} from 'react-native';
import { Card, Text, Searchbar, Chip } from 'react-native-paper';
import { useNavigation } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { RootStackParamList, Lead } from '../services/api';
import { api } from '../services/api';
import LeadCard from '../components/LeadCard';

type NavigationProp = NativeStackNavigationProp<RootStackParamList>;

export default function LeadsListScreen() {
  const navigation = useNavigation<NavigationProp>();
  const [leads, setLeads] = useState<Lead[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [filter, setFilter] = useState<'all' | 'new' | 'high'>('all');

  const loadLeads = async () => {
    try {
      const params: any = { page: 1, page_size: 50 };
      
      if (filter === 'new') {
        params.status = 'new';
      } else if (filter === 'high') {
        params.min_score = 0.7;
      }
      
      const response = await api.getLeads(params);
      setLeads(response.leads);
    } catch (error) {
      console.error('Error loading leads:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadLeads();
  }, [filter]);

  const handleRefresh = () => {
    setRefreshing(true);
    loadLeads();
  };

  const handleLeadPress = (leadId: number) => {
    navigation.navigate('LeadDetail', { leadId });
  };

  const filteredLeads = leads.filter((lead) => {
    if (!searchQuery) return true;
    const query = searchQuery.toLowerCase();
    return (
      lead.summary.toLowerCase().includes(query) ||
      lead.email_message?.subject.toLowerCase().includes(query) ||
      (lead.requested_items || []).some((item) =>
        item.toLowerCase().includes(query)
      )
    );
  });

  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <Searchbar
        placeholder="Search leads..."
        onChangeText={setSearchQuery}
        value={searchQuery}
        style={styles.searchbar}
      />
      
      <View style={styles.filterContainer}>
        <Chip
          selected={filter === 'all'}
          onPress={() => setFilter('all')}
          style={styles.chip}
        >
          All
        </Chip>
        <Chip
          selected={filter === 'new'}
          onPress={() => setFilter('new')}
          style={styles.chip}
        >
          New
        </Chip>
        <Chip
          selected={filter === 'high'}
          onPress={() => setFilter('high')}
          style={styles.chip}
        >
          High Priority
        </Chip>
      </View>

      <FlatList
        data={filteredLeads}
        keyExtractor={(item) => item.id.toString()}
        renderItem={({ item }) => (
          <LeadCard lead={item} onPress={() => handleLeadPress(item.id)} />
        )}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={handleRefresh} />
        }
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Text>No leads found</Text>
          </View>
        }
      />
    </View>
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
  searchbar: {
    margin: 8,
  },
  filterContainer: {
    flexDirection: 'row',
    paddingHorizontal: 8,
    paddingVertical: 4,
    gap: 8,
  },
  chip: {
    marginRight: 4,
  },
  emptyContainer: {
    padding: 32,
    alignItems: 'center',
  },
});

