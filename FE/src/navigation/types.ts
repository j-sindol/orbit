// Navigation types
import type { NavigatorScreenParams } from '@react-navigation/native';

export type RootStackParamList = {
  // Auth screens
  Login: undefined;
  Register: undefined;
  // Main Tabs
  MainTabs: NavigatorScreenParams<MainTabParamList>;
};

export type MainTabParamList = {
  Home: undefined;
  Report: undefined;
  Voice: undefined;
  Settings: undefined;
};

// Navigation prop types
// React Navigation requires namespace for type augmentation
/* eslint-disable @typescript-eslint/no-namespace */
declare global {
  namespace ReactNavigation {
    interface RootParamList extends RootStackParamList {}
  }
}
/* eslint-enable @typescript-eslint/no-namespace */
