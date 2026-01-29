// Navigation types

export type RootStackParamList = {
  // Auth screens
  Login: undefined;
  Register: undefined;
  //Registration screens
  DeviceRegistration: undefined;
  ChildProfile: undefined;
  // Main Tabs
  MainTabs: undefined;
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
