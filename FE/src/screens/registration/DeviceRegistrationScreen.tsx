import { Button, Text } from '@/components/common';
import { COLORS, SIZES } from '@/constants';
import { ASYNC_STORAGE_KEYS } from '@/constants/keys';
import { useResponsive } from '@/hooks/useResponsive';
import type { RootStackParamList } from '@/navigation/types';
import { childrenApi, devicesApi, usersApi } from '@/services';
import { useAuthStore } from '@/store';
import type { ChildProfile, DeviceStatus } from '@/store/registrationStore';
import { useRegistrationStore } from '@/store/registrationStore';
import {
  bgBackground,
  createResponsiveStyles,
  flex1,
  fontSize,
  mb,
  textPrimary,
  textSecondary
} from '@/utils/styles';
import { Ionicons } from '@expo/vector-icons';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useNavigation } from '@react-navigation/native';
import type { StackNavigationProp } from '@react-navigation/stack';
import React, { useState } from 'react';
import { KeyboardAvoidingView, Platform, ScrollView, StatusBar, TextInput, TouchableOpacity, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

const PRIMARY_BLUE = COLORS.primary;
const PLACEHOLDER_GRAY = COLORS.secondary;

type DeviceRegistrationNavigationProp =
  StackNavigationProp<RootStackParamList, 'DeviceRegistration'>;

export function DeviceRegistrationScreen() {
  const navigation = useNavigation<DeviceRegistrationNavigationProp>();
  const insets = useSafeAreaInsets();
  const topInset = insets.top || (Platform.OS === 'android' ? (StatusBar.currentHeight ?? 0) : 0);
  const { scale, verticalScale, fontScale } = useResponsive();
  const [serialNumber, setSerialNumber] = useState('');
  const [errorMessage, setErrorMessage] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const { accessToken, refreshTokens } = useAuthStore();

  const styles = createResponsiveStyles(
    {
      container: [flex1, bgBackground],
      scrollContent: [
        {
          flexGrow: 1,
        },
      ],
      headerContainer: [
        {
          paddingTop: Platform.OS === 'ios' ? verticalScale(40) : verticalScale(16),
          paddingBottom: scale(16),
          marginBottom: scale(32),
        },
      ],
      header: [
        {
          flexDirection: 'row' as const,
          alignItems: 'center' as const,
          justifyContent: 'center' as const,
          paddingHorizontal: scale(16),
        },
        mb(scale(SIZES.spacing.md)),
      ],
      form: [
        {
          paddingHorizontal: scale(16),
        },
      ],
      backButton: {
        position: 'absolute' as const,
        left: scale(8),
        width: scale(24),
        height: scale(24),
        justifyContent: 'center' as const,
        alignItems: 'center' as const,
      },
      title: [
        {
          fontSize: fontScale(20),
          color: PRIMARY_BLUE,
          textAlign: 'center' as const,
        },
      ],
      label: [
        fontSize(fontScale(SIZES.fontSize.large)),
        textPrimary,
        mb(scale(SIZES.spacing.xs)),
      ],
      description: [
        fontSize(fontScale(SIZES.fontSize.normal)),
        textSecondary,
        mb(scale(SIZES.spacing.lg)),
      ],
      inputContainer: [
        {
          borderBottomWidth: 2,
          borderBottomColor: PRIMARY_BLUE,
          paddingBottom: scale(6),
        },
      ],
      input: [
        fontSize(fontScale(SIZES.fontSize.normal)),
        textPrimary,
        { paddingVertical: scale(10) },
      ],
      errorText: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: COLORS.error, marginTop: scale(8) },
      ],
      buttonContainer: [
        {
          marginTop: verticalScale(SIZES.spacing.md),
        },
      ],
    },
    { scale, verticalScale, fontScale }
  );

  const parseNotes = (notes: string | null | undefined): string[] | undefined => {
    if (!notes) return undefined;
    const parsed = notes
      .split('\n')
      .map((item) => item.trim())
      .filter(Boolean);
    return parsed.length > 0 ? parsed : undefined;
  };

  const getAgeInMonthsFromDateString = (dateStr: string): number => {
    const normalized = dateStr.replace(/-/g, '');
    const y = parseInt(normalized.slice(0, 4), 10);
    const m = parseInt(normalized.slice(4, 6), 10);
    const d = parseInt(normalized.slice(6, 8), 10);
    if (!Number.isFinite(y) || !Number.isFinite(m) || !Number.isFinite(d)) return 0;
    const birth = new Date(y, m - 1, d);
    const today = new Date();
    return (today.getFullYear() - birth.getFullYear()) * 12 + (today.getMonth() - birth.getMonth());
  };

  const handleRegister = async () => {
    const trimmedSerial = serialNumber.trim();
    if (!trimmedSerial) {
      setErrorMessage('시리얼 넘버를 입력해주세요.');
      return;
    }

    if (isSubmitting) return;
    setIsSubmitting(true);

    let token = accessToken;
    if (!token) {
      const refreshed = await refreshTokens();
      if (refreshed) {
        token = useAuthStore.getState().accessToken;
      }
    }

    if (!token) {
      setIsSubmitting(false);
      setErrorMessage('로그인이 필요합니다.');
      return;
    }

    try {
      setErrorMessage('');

      // 1) 새 기기 생성 시도
      try {
        await devicesApi.createDevice(token, {
          serial_no: trimmedSerial,
          model_name: 'OrbitCare-V1',
          firmware_version: 'v1.0',
        });
      } catch (createErr: unknown) {
        const createError = createErr as { status?: number };
        if (createError?.status !== 409) {
          throw createErr;
        }
      }

      // 2) 기기 연동
      const linkResponse = await usersApi.linkDevice(token, trimmedSerial);
      useRegistrationStore.getState().setDeviceRegistered(true);

      const deviceDetails = await devicesApi.getDevice(token, linkResponse.device_id);
      const deviceInfo: DeviceStatus = {
        batteryPercent: 100,
        isOnline: true,
        isOperating: false,
        serial_no: linkResponse.serial_no,
        model_name: deviceDetails.model_name,
        firmware_version: deviceDetails.firmware_version,
      };
      useRegistrationStore.getState().setDeviceInfo(deviceInfo);

      // 기기 등록 상태를 AsyncStorage에 저장
      try {
        await AsyncStorage.setItem(ASYNC_STORAGE_KEYS.DEVICE_REGISTERED, 'true');
        await AsyncStorage.setItem(ASYNC_STORAGE_KEYS.DEVICE_INFO, JSON.stringify(deviceInfo));
      } catch (error) {
        console.error('기기 등록 상태 저장 실패:', error);
      }

      try {
        const child = await childrenApi.getChild(token);
        const childProfile: ChildProfile = {
          childId: String(child.id),
          name: child.name,
          ageInMonths: getAgeInMonthsFromDateString(child.birth),
          gender: child.gender,
          notes: parseNotes(child.notes),
        };
        useRegistrationStore.getState().setChildProfileRegistered(true);
        useRegistrationStore.getState().setChildProfile(childProfile);
        try {
          await AsyncStorage.setItem(ASYNC_STORAGE_KEYS.CHILD_PROFILE_REGISTERED, 'true');
          await AsyncStorage.setItem(ASYNC_STORAGE_KEYS.CHILD_PROFILE_DATA, JSON.stringify(childProfile));
        } catch (_) {}
        navigation.navigate('MainTabs' as never);
        return;
      } catch (error) {
        const err = error as { status?: number; data?: unknown };
        const detail =
          err?.data && typeof err.data === 'object' && 'detail' in err.data
            ? (err.data as { detail?: string }).detail
            : null;
        if (err?.status === 404 || detail === 'Child not found') {
          navigation.navigate('ChildProfile' as never);
          return;
        }
        // If child fetch fails for other reasons, continue to child registration.
        navigation.navigate('ChildProfile' as never);
        return;
      }
    } catch (error) {
      const err = error as { status?: number; data?: unknown };
      const detail =
        err?.data && typeof err.data === 'object' && 'detail' in err.data
          ? (err.data as { detail?: string }).detail
          : null;


      if (err?.status === 400 && detail === 'INVALID_SERIAL') {
        setErrorMessage('시리얼 넘버가 올바르지 않습니다.');
        return;
      }
      if (err?.status === 404 && detail === 'DEVICE_NOT_FOUND') {
        setErrorMessage('해당 기기를 찾을 수 없습니다.');
        return;
      }
      setErrorMessage('기기 등록에 실패했습니다. 다시 시도해주세요.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <View style={[styles.container, { paddingTop: topInset, paddingLeft: insets.left, paddingRight: insets.right, paddingBottom: insets.bottom }]}>
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={flex1}
      >
        <ScrollView
          contentContainerStyle={styles.scrollContent}
          showsVerticalScrollIndicator={false}
        >
          {/* 헤더 */}
          <View style={styles.headerContainer}>
            <View style={styles.header}>
              <TouchableOpacity style={styles.backButton} onPress={() => navigation.goBack()}>
                <Ionicons name="chevron-back" size={24} color="#000" />
              </TouchableOpacity>
              <Text style={styles.title} fontWeight="bold">기기 등록</Text>
            </View>
          </View>

          <View style={styles.form}>
            {/* 시리얼 넘버 입력 */}
            <View>
              <Text style={styles.label} fontWeight="bold">시리얼 넘버</Text>
              <Text style={styles.description} fontWeight="regular">
                보유하신 기기의 시리얼 넘버를 입력해주세요.
              </Text>
              <View style={styles.inputContainer}>
                <TextInput
                  style={styles.input}
                  placeholder="시리얼 넘버를 입력해주세요"
                  placeholderTextColor={PLACEHOLDER_GRAY}
                  value={serialNumber}
                  onChangeText={(value) => {
                    setSerialNumber(value);
                    if (errorMessage) setErrorMessage('');
                  }}
                  autoCapitalize="none"
                  autoCorrect={false}
                />
              </View>
            </View>

            {/* 등록 버튼 */}
            <View style={styles.buttonContainer}>
              <Button
                title="기기 등록"
                onPress={handleRegister}
                variant="primary"                
                disabled={isSubmitting}
                style={isSubmitting ? { backgroundColor: COLORS.secondary } : undefined}
              />
            </View>
              {!!errorMessage && (
                <Text style={styles.errorText} fontWeight="regular">
                  {errorMessage}
                </Text>
              )}
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </View>
  );
}
