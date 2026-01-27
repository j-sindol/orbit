// Navigation types
import type { NavigatorScreenParams } from '@react-navigation/native';

export type RootStackParamList = {
  MainTabs: NavigatorScreenParams<MainTabParamList>;
  // Add other stack screens here if needed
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
