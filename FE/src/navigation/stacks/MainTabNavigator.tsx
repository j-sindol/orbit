import { COLORS, ROUTES } from '@/constants';
import { useRegistrationStore } from '@/store/registrationStore';
import { HomeScreen, ReportScreen, SettingsScreen } from '@/screens';
import { Ionicons } from '@expo/vector-icons';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import React from 'react';
import { Platform } from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import type { MainTabParamList } from '../types';

const Tab = createBottomTabNavigator<MainTabParamList>();

export function MainTabNavigator() {
  const insets = useSafeAreaInsets();
  const navigation = useNavigation();
  const { deviceRegistered, childProfileRegistered } = useRegistrationStore();
  const isFullyRegistered = deviceRegistered && childProfileRegistered;

  return (
    <Tab.Navigator
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: COLORS.primary,
        tabBarInactiveTintColor: COLORS.primary + '80',
        tabBarShowLabel: false,
        tabBarStyle: {
          paddingTop: Platform.OS === 'android' ? 6 : 4,
          paddingBottom: insets.bottom ? 16 : 20,
          height: Platform.OS === 'android' ? 70 : 80,
        },
        tabBarItemStyle: {
          paddingTop: 2,
          paddingBottom: 20,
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
        component={ReportScreen}
        options={{
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="document-text" size={size} color={color} />
          ),
        }}
        listeners={{
          tabPress: (e) => {
            if (!isFullyRegistered) {
              e.preventDefault();
              navigation.navigate(ROUTES.DEVICE_REGISTRATION);
            }
          },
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
