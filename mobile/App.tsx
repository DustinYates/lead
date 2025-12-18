import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { PaperProvider } from 'react-native-paper';
import AppNavigator from './src/navigation/AppNavigator';
import { NotificationProvider } from './src/services/notifications';

export default function App() {
  return (
    <SafeAreaProvider>
      <PaperProvider>
        <NotificationProvider>
          <NavigationContainer>
            <AppNavigator />
          </NavigationContainer>
        </NotificationProvider>
      </PaperProvider>
    </SafeAreaProvider>
  );
}

