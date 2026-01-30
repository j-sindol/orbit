import { ASYNC_STORAGE_KEYS } from "@/constants/keys";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { usersApi } from "@/services";
import { create } from "zustand";

interface RegistrationState {
    deviceRegistered: boolean;
    childProfileRegistered: boolean;
    deviceInfo: DeviceStatus | null;
    childProfile: ChildProfile | null;
    setDeviceRegistered: (value: boolean) => void;
    setChildProfileRegistered: (value: boolean) => void;
    setDeviceInfo: (info: DeviceStatus|null) => void;
    setChildProfile: (profile: ChildProfile|null) => void;
    initializeRegistrationState: () => Promise<void>;
    syncDeviceRegisteredFromServer: (accessToken: string) => Promise<void>;
    resetRegistrationState: () => Promise<void>;
}

export interface DeviceStatus {
    batteryPercent: number;
    isOnline: boolean;
    isOperating: boolean;
}

export interface ChildProfile {
  childId: string;
  name: string;
  ageInMonths: number;
  gender?: 'M' | 'F';
  profileImage?: string;
  notes?: string[];
}

export const useRegistrationStore = create<RegistrationState>((set) => ({
    deviceRegistered: false,
    childProfileRegistered: false,
    deviceInfo: null,
    childProfile: null,
    setDeviceRegistered: (value) => set({ deviceRegistered: value }),
    setChildProfileRegistered: (value) => set({ childProfileRegistered: value }),
    setDeviceInfo: (info) => set({ deviceInfo: info }),
    setChildProfile: (profile) => set({ childProfile: profile }),
    initializeRegistrationState: async () => {
        try {
            const [deviceValue, profileValue, deviceInfoStr, childProfileStr] = await Promise.all([
              AsyncStorage.getItem(ASYNC_STORAGE_KEYS.DEVICE_REGISTERED),
              AsyncStorage.getItem(ASYNC_STORAGE_KEYS.CHILD_PROFILE_REGISTERED),
              AsyncStorage.getItem(ASYNC_STORAGE_KEYS.DEVICE_INFO),
              AsyncStorage.getItem(ASYNC_STORAGE_KEYS.CHILD_PROFILE_DATA),
            ]);
            let deviceInfo: DeviceStatus | null = null;
            let childProfile: ChildProfile | null = null;
            if (deviceInfoStr) {
              try {
                deviceInfo = JSON.parse(deviceInfoStr) as DeviceStatus;
              } catch (_) {}
            }
            if (childProfileStr) {
              try {
                childProfile = JSON.parse(childProfileStr) as ChildProfile;
              } catch (_) {}
            }
            set({
              deviceRegistered: deviceValue === 'true',
              childProfileRegistered: profileValue === 'true',
              deviceInfo,
              childProfile,
            });
          } catch (error) {
            console.error('Failed to load registration state:', error);
          }
        },
    syncDeviceRegisteredFromServer: async (accessToken: string) => {
        try {
            const profile = await usersApi.getMe(accessToken);
            const hasDevice = profile.device_id != null;
            set({ deviceRegistered: hasDevice });
            await AsyncStorage.setItem(ASYNC_STORAGE_KEYS.DEVICE_REGISTERED, hasDevice ? 'true' : 'false');
        } catch (error) {
            console.warn('Failed to sync device registration state:', error);
        }
    },
    resetRegistrationState: async () => {
        try {
            await Promise.all([
                AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.DEVICE_REGISTERED),
                AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.CHILD_PROFILE_REGISTERED),
                AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.DEVICE_INFO),
                AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.CHILD_PROFILE_DATA),
            ]);
            set({
                deviceRegistered: false,
                childProfileRegistered: false,
                deviceInfo: null,
                childProfile: null,
            });
        } catch (error) {
            console.error('Failed to reset registration state:', error);
        }
    },
}));
