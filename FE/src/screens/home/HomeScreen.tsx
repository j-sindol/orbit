import { ROUTES, SIZES } from '@/constants';
import { useResponsive } from '@/hooks/useResponsive';
import type { RootStackParamList } from '@/navigation/types';
import { useAuthStore } from '@/store';
import { useRegistrationStore } from '@/store/registrationStore';
import { bgBackground, createResponsiveStyles, flex1, px } from '@/utils/styles';
import { useFocusEffect, useNavigation } from '@react-navigation/native';
import type { StackNavigationProp } from '@react-navigation/stack';
import React, { useCallback, useState } from 'react';
import { Platform, ScrollView, StatusBar, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { formatDateKey, getMockReports } from '@/data/mockReports';
import { ChildProfileCard } from './components/ChildProfileCard';
import { DailyReportSection } from './components/DailyReportSection';
import { DeviceStatusCard } from './components/DeviceStatusCard';
import { HomeHeader } from './components/HomeHeader';
import { RegistrationButtons } from './components/RegistrationButtons';
import { RegistrationProgress } from './components/RegistrationProgress';
import { ServiceGuideCard } from './components/ServiceGuideCard';
import { TimelineSection } from './components/TimeLineSection';


interface HomeScreenProps {
  nickname?: string;
  onDeviceRegister?: () => void;
  onProfileRegister?: () => void;
}

type HomeScreenNavigationProp = StackNavigationProp<RootStackParamList>;

export function HomeScreen({
  nickname = '사용자',
  onDeviceRegister,
  onProfileRegister,
}: HomeScreenProps) {

  const { nickname: storedNickname, accessToken } = useAuthStore();
  const navigation = useNavigation<HomeScreenNavigationProp>();
  const insets = useSafeAreaInsets();
  const topInset = insets.top || (Platform.OS === 'android' ? (StatusBar.currentHeight ?? 0) : 0);
  const { scale, verticalScale, fontScale } = useResponsive();
  const { deviceRegistered, childProfileRegistered, deviceInfo, childProfile, initializeRegistrationState, syncDeviceRegisteredFromServer } = useRegistrationStore();
  const todayKey = formatDateKey(new Date());
  const todayMockReport = getMockReports()[todayKey]?.report ?? null;
  const [dailyReport, setDailyReport] = useState<string | null>(null);
  const [isLoadingReport, setIsLoadingReport] = useState(false);
  const reportToShow = dailyReport ?? todayMockReport;

  const isFullyRegistered = deviceRegistered && childProfileRegistered;

  useFocusEffect(
    useCallback(() => {
      initializeRegistrationState();
      if (accessToken) {
        syncDeviceRegisteredFromServer(accessToken);
      }
    }, [initializeRegistrationState, syncDeviceRegisteredFromServer, accessToken])
  );

  const styles = createResponsiveStyles(
    {
      container: [flex1, bgBackground],
      scrollContent: [
        px(scale(SIZES.spacing.lg)),
        { paddingTop: verticalScale(SIZES.spacing.lg), paddingBottom: scale(100) },
      ],
    },
    { scale, verticalScale, fontScale }
  );

  const handleDeviceRegistration = () => {
    if (onDeviceRegister) {
      onDeviceRegister();
    } else {
      navigation.navigate(ROUTES.DEVICE_REGISTRATION);
    }
  };

  const handleChildProfileSetup = () => {
    if (!deviceRegistered) return;
    if (onProfileRegister) {
      onProfileRegister();
    } else {
      navigation.navigate(ROUTES.CHILD_PROFILE);
    }
  };

  const handleCreateDailyReport = async () => {
    if (!isFullyRegistered) return;
    setIsLoadingReport(true);

    try {
      await new Promise((resolve) => setTimeout(resolve, 1500));
      setDailyReport(getMockReports()[formatDateKey(new Date())].report);
    } catch (error) {
      console.error('리포트 생성 실패:', error);
    } finally {
      setIsLoadingReport(false);
    }
  };

  return (
    <View style={[styles.container, { paddingTop: topInset, paddingLeft: insets.left, paddingRight: insets.right}]}>
      <ScrollView contentContainerStyle={styles.scrollContent} showsVerticalScrollIndicator={false}>
        <HomeHeader
          nickname={storedNickname || nickname}
          hasDevice={deviceRegistered}
          hasChildProfile={childProfileRegistered}
        />

        {!isFullyRegistered && <ServiceGuideCard />}

        {!isFullyRegistered && (
          <RegistrationProgress
            deviceRegistered={deviceRegistered}
            profileRegistered={childProfileRegistered}
          />
        )}

        <RegistrationButtons
          deviceRegistered={deviceRegistered}
          profileRegistered={childProfileRegistered}
          onDevicePress={handleDeviceRegistration}
          onProfilePress={handleChildProfileSetup}
        />

        {deviceRegistered && deviceInfo && <DeviceStatusCard status={deviceInfo} />}
        {childProfileRegistered && childProfile && <ChildProfileCard profile={childProfile} />}

        <DailyReportSection
          isFullyRegistered={isFullyRegistered}
          isLoading={isLoadingReport}
          report={reportToShow}
          onGenerate={handleCreateDailyReport}
        />

        <TimelineSection isFullyRegistered={isFullyRegistered} />
      </ScrollView>
    </View>
  );
}
