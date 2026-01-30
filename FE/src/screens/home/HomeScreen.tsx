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

  // 등록 상태 관리
  const { deviceRegistered, childProfileRegistered, deviceInfo, childProfile, initializeRegistrationState, syncDeviceRegisteredFromServer } = useRegistrationStore();
  const [dailyReport, setDailyReport] = useState<string | null>(null);
  const [isLoadingReport, setIsLoadingReport] = useState(false);

  const isFullyRegistered = deviceRegistered && childProfileRegistered;

  // 화면 포커스 시 등록 상태 확인 (등록 화면에서 돌아왔을 때)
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

  // 기기 등록 핸들러
  const handleDeviceRegistration = () => {
    if (onDeviceRegister) {
      onDeviceRegister();
    } else {
      navigation.navigate(ROUTES.DEVICE_REGISTRATION);
    }
  };

  // 아이 프로필 설정 핸들러
  const handleChildProfileSetup = () => {
    if (!deviceRegistered) {
      console.log('기기를 먼저 등록해주세요');
      return;
    }
    if (onProfileRegister) {
      onProfileRegister();
    } else {
      navigation.navigate(ROUTES.CHILD_PROFILE);
    }
  };

  // 탐사 일지 생성 핸들러
  const handleCreateDailyReport = async () => {
    if (!isFullyRegistered) return;

    console.log('탐사 일지 생성 시작');
    setIsLoadingReport(true);

    try {
      // TODO: 실제 API 호출
      // const response = await api.createDailyReport(childProfile.childId);
      // setDailyReport(response.data.reportText);

      // 임시 시뮬레이션
      await new Promise((resolve) => setTimeout(resolve, 1500));
      setDailyReport(
        `오늘 ${childProfile?.name || '아이'}가 음악 활동에 특히 관심을 보였습니다. 오후 3시경 피아노 연주를 30분간 즐겼으며, 동요 "작은 별"을 반복해서 들었습니다. 집중력이 높았고 즐거운 표정을 지었습니다.`
      );
    } catch (error) {
      console.error('리포트 생성 실패:', error);
    } finally {
      setIsLoadingReport(false);
    }
  };

  return (
    <View style={[styles.container, { paddingTop: topInset, paddingLeft: insets.left, paddingRight: insets.right}]}>
      <ScrollView contentContainerStyle={styles.scrollContent} showsVerticalScrollIndicator={false}>
        {/* 헤더 */}
        <HomeHeader
          nickname={storedNickname || nickname}
          hasDevice={deviceRegistered}
          hasChildProfile={childProfileRegistered}
        />

        {/* 서비스 안내 카드 - 등록 완료 전에만 표시 */}
        {!isFullyRegistered && <ServiceGuideCard />}

        {/* 등록 진행 상태 */}
        {!isFullyRegistered && (
          <RegistrationProgress
            deviceRegistered={deviceRegistered}
            profileRegistered={childProfileRegistered}
          />
        )}

        {/* 등록 버튼들 */}
        <RegistrationButtons
          deviceRegistered={deviceRegistered}
          profileRegistered={childProfileRegistered}
          onDevicePress={handleDeviceRegistration}
          onProfilePress={handleChildProfileSetup}
        />

        {/* 기기 상태 (기기 등록됐을 때만) */}
        {deviceRegistered && deviceInfo && <DeviceStatusCard status={deviceInfo} />}

        {/* 아이 프로필 (아이 프로필 등록됐을 때만) */}
        {childProfileRegistered && childProfile && <ChildProfileCard profile={childProfile} />}

        {/* 탐사 일지 */}
        <DailyReportSection
          isFullyRegistered={isFullyRegistered}
          isLoading={isLoadingReport}
          report={dailyReport}
          onGenerate={handleCreateDailyReport}
        />

        {/* 타임라인 */}
        <TimelineSection isFullyRegistered={isFullyRegistered} />
      </ScrollView>
    </View>
  );
}
