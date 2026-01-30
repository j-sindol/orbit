import { ASYNC_STORAGE_KEYS } from "@/constants/keys";
import AsyncStorage from "@react-native-async-storage/async-storage";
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
    resetRegistrationState: () => Promise<void>;
}

export interface DeviceStatus {
    batteryPercent: number;
    isOnline: boolean;
    isOperating: boolean;
    /** DB 저장용 */
    serial_no?: string;
    model_name?: string;
    firmware_version?: string;
}

export interface ChildProfile {
  childId: string;
  name: string;
  ageInMonths: number;
  /** 생년월일 8자리 (YYYYMMDD), 표시 시 점으로 파싱 */
  birthDate?: string;
  gender?: 'M' | 'F';
  profileImage?: string;
  notes?: string[];
}

export const useRegistrationStore = create<RegistrationState>((set, get) => ({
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
            // 이미 스토어에 childProfile이 있으면 덮어쓰지 않음 → 수정 후 메인 복귀 시 반영 유지
            const currentChild = get().childProfile;
            set({
              deviceRegistered: deviceValue === 'true',
              childProfileRegistered: profileValue === 'true',
              deviceInfo,
              childProfile: currentChild != null ? currentChild : childProfile,
            });
          } catch (error) {
            console.error('Failed to load registration state:', error);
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