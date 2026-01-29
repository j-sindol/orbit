import { Text } from '@/components/common';
import { ROUTES } from '@/constants';
import { HomeScreen, SettingsScreen } from '@/screens';
import { Ionicons } from '@expo/vector-icons';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import React from 'react';
import { Platform, View } from 'react-native';
import type { MainTabParamList } from '../types';

// Screens (will be created later)
// import { HomeScreen } from '@/screens/home';
// import { ReportScreen } from '@/screens/report';
// import { VoiceScreen } from '@/screens/voice';
// import { SettingsScreen } from '@/screens/settings';

const Tab = createBottomTabNavigator<MainTabParamList>();

export function MainTabNavigator() {
  return (
    <Tab.Navigator
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: '#000000',
        tabBarInactiveTintColor: '#666666',
        tabBarShowLabel: false, // 아이콘만 표시
        tabBarStyle: {
          paddingTop: Platform.OS === 'android' ? 8 : 4,
          paddingBottom: Platform.OS === 'android' ? 8 : 20,
          height: Platform.OS === 'android' ? 60 : 80,
        },
        tabBarItemStyle: {
          paddingVertical: 4,
        },
      }}
    >
      <Tab.Screen
        name={ROUTES.HOME}
        component={HomeScreen}
        options={{
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="home" size={size} color={color} />
          ),
        }}
      />
      <Tab.Screen
        name={ROUTES.REPORT}
        component={PlaceholderScreen}
        options={{
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="document-text" size={size} color={color} />
          ),
        }}
      />
      <Tab.Screen
        name={ROUTES.VOICE}
        component={PlaceholderScreen}
        options={{
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="mic" size={size} color={color} />
          ),
        }}
      />
      <Tab.Screen
        name={ROUTES.SETTINGS}
        component={SettingsScreen}
        options={{
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="settings" size={size} color={color} />
          ),
        }}
      />
    </Tab.Navigator>
  );
}

// Placeholder component (will be replaced with actual screens)
function PlaceholderScreen() {
  return (
    <View style={{ flex: 1, justifyContent: 'center', alignItems: 'center' }}>
      <Text>화면 준비 중...</Text>
    </View>
  );
}
