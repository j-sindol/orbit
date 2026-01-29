import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createStackNavigator } from '@react-navigation/stack';
import type { RootStackParamList } from './types';
import { MainTabNavigator } from './stacks/MainTabNavigator';
import { 
  LoginScreen, 
  RegisterScreen,
  DeviceRegistrationScreen,
  ChildProfileScreen,
} from '@/screens';
import { ROUTES } from '@/constants';
import { useAuthStore } from '@/store';

const Stack = createStackNavigator<RootStackParamList>();

export function AppNavigator() {
  const { isAuthenticated, hasHydrated } = useAuthStore();
  if (!hasHydrated) {
    return null;
  }
  return (
    <NavigationContainer>
      <Stack.Navigator
        screenOptions={{
          headerShown: false,
        }}
        initialRouteName={isAuthenticated ? 'MainTabs' : ROUTES.LOGIN}
      >
        <Stack.Screen name={ROUTES.LOGIN} component={LoginScreen} />
        <Stack.Screen name={ROUTES.REGISTER} component={RegisterScreen} />
        <Stack.Screen name={ROUTES.DEVICE_REGISTRATION} component={DeviceRegistrationScreen} />
        <Stack.Screen name={ROUTES.CHILD_PROFILE} component={ChildProfileScreen} />
        <Stack.Screen name="MainTabs" component={MainTabNavigator} />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
