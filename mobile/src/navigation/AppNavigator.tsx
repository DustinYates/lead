import React from 'react';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import LeadsListScreen from '../screens/LeadsList';
import LeadDetailScreen from '../screens/LeadDetail';
import SettingsScreen from '../screens/Settings';

export type RootStackParamList = {
  LeadsList: undefined;
  LeadDetail: { leadId: number };
  Settings: undefined;
};

const Stack = createNativeStackNavigator<RootStackParamList>();
const Tab = createBottomTabNavigator();

function LeadsStack() {
  return (
    <Stack.Navigator>
      <Stack.Screen
        name="LeadsList"
        component={LeadsListScreen}
        options={{ title: 'Leads' }}
      />
      <Stack.Screen
        name="LeadDetail"
        component={LeadDetailScreen}
        options={{ title: 'Lead Details' }}
      />
    </Stack.Navigator>
  );
}

export default function AppNavigator() {
  return (
    <Tab.Navigator>
      <Tab.Screen
        name="Leads"
        component={LeadsStack}
        options={{ headerShown: false }}
      />
      <Tab.Screen
        name="Settings"
        component={SettingsScreen}
        options={{ title: 'Settings' }}
      />
    </Tab.Navigator>
  );
}

