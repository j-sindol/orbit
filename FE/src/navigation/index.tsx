import { ROUTES } from '@/constants';
import {
    ChildProfileScreen,
    DeviceRegistrationScreen,
    LoginScreen,
    MyPageScreen,
    PasswordReconfirmScreen,
    RegisterScreen,
} from '@/screens';
import { NavigationContainer } from '@react-navigation/native';
import { createStackNavigator } from '@react-navigation/stack';
import React from 'react';
import { navigationRef } from './rootNavigation';
import { MainTabNavigator } from './stacks/MainTabNavigator';
import type { RootStackParamList } from './types';

const Stack = createStackNavigator<RootStackParamList>();

export { resetToLogin } from './rootNavigation';

export function AppNavigator() {
  return (
    <NavigationContainer ref={navigationRef}>
      <Stack.Navigator
        screenOptions={{
          headerShown: false,
        }}
        initialRouteName={ROUTES.LOGIN}
      >
        <Stack.Screen name={ROUTES.LOGIN} component={LoginScreen} />
        <Stack.Screen name={ROUTES.REGISTER} component={RegisterScreen} />
        <Stack.Screen name={ROUTES.DEVICE_REGISTRATION} component={DeviceRegistrationScreen} />
        <Stack.Screen name={ROUTES.CHILD_PROFILE} component={ChildProfileScreen} />
        <Stack.Screen name="MainTabs" component={MainTabNavigator} />
        <Stack.Screen name={ROUTES.PASSWORD_RECONFIRM} component={PasswordReconfirmScreen} />
        <Stack.Screen name={ROUTES.MY_PAGE} component={MyPageScreen} />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
