import { COLORS } from '@/constants';
import { AppNavigator } from '@/navigation';
import { SplashScreen } from '@/screens';
import { useAuthStore } from '@/store';
import { useFonts } from 'expo-font';
import * as ExpoSplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';
import React, { useCallback, useEffect, useState } from 'react';
import { Platform, StyleSheet, useWindowDimensions, View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

const WEB_APP_MAX_WIDTH = 428;

// 손글씨 폰트는 패키지 미설치/로드 실패 시 앱이 멈추지 않도록 선택적 로드
function getHandwritingFonts(): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  try {
    // eslint-disable-next-line @typescript-eslint/no-var-requires -- 선택적 폰트 패키지
    const nanumModule = require('@expo-google-fonts/nanum-pen-script');
    // eslint-disable-next-line @typescript-eslint/no-var-requires -- 선택적 폰트 패키지
    const gamjaModule = require('@expo-google-fonts/gamja-flower');
    if (nanumModule?.NanumPenScript_400Regular) out.NanumPenScript_400Regular = nanumModule.NanumPenScript_400Regular;
    if (gamjaModule?.GamjaFlower_400Regular) out.GamjaFlower_400Regular = gamjaModule.GamjaFlower_400Regular;
  } catch {
    // 패키지 없거나 로드 실패 시 무시
  }
  return out;
}

// 탐사 일지용 GangwonEduSaeeum (로컬 assets/fonts에 .otf 추가 시 적용)
// function getGangwonFont(): Record<string, unknown> {
//   try {
//     // eslint-disable-next-line @typescript-eslint/no-var-requires -- 선택적 폰트
//     return { GangwonEduSaeeum: require('@/assets/fonts/GangwonEduSaeeum_OTFMediumA.ttf') };
//   } catch {
//     return { GangwonEduSaeeum: { uri: 'https://cdn.jsdelivr.net/gh/projectnoonnu/noonfonts_2201-2@1.0/GangwonEduSaeum_OTFMediumA.ttf' } };
//   }
// }

// 앱이 준비될 때까지 스플래시 화면 유지
ExpoSplashScreen.preventAutoHideAsync();

export default function App() {
  const { width: windowWidth } = useWindowDimensions();
  const { hydrate } = useAuthStore();
  const [fontsLoaded, fontError] = useFonts({
    'Pretendard-Thin': require('@/assets/fonts/Pretendard-Thin.otf'),
    'Pretendard-ExtraLight': require('@/assets/fonts/Pretendard-ExtraLight.otf'),
    'Pretendard-Light': require('@/assets/fonts/Pretendard-Light.otf'),
    'Pretendard-Regular': require('@/assets/fonts/Pretendard-Regular.otf'),
    'Pretendard-Medium': require('@/assets/fonts/Pretendard-Medium.otf'),
    'Pretendard-SemiBold': require('@/assets/fonts/Pretendard-SemiBold.otf'),
    'Pretendard-Bold': require('@/assets/fonts/Pretendard-Bold.otf'),
    'Pretendard-ExtraBold': require('@/assets/fonts/Pretendard-ExtraBold.otf'),
    'Pretendard-Black': require('@/assets/fonts/Pretendard-Black.otf'),
    ...getHandwritingFonts(),
    // 탐사 일지용 강원교육새움 (로컬 파일 없으면 미적용, assets/fonts에 .otf 추가 시 require로 교체)
    // ...getGangwonFont(),
  });

  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    if (fontError) setIsReady(true);
  }, [fontError]);

  useEffect(() => {
    let cancelled = false;

    async function prepare() {
      try {
        if (fontsLoaded) {
          // 최소 스플래시 표시 시간
          await new Promise(resolve => setTimeout(resolve, 2000));

          // 웹 환경에서 폰트가 완전히 로드될 때까지 추가 대기
          if (Platform.OS === 'web' && typeof document !== 'undefined') {
            try {
              await document.fonts.ready;
              await new Promise(resolve => setTimeout(resolve, 300));
            } catch {
              // 무시
            }
          } else {
            await new Promise(resolve => setTimeout(resolve, 100));
          }

          await hydrate();
          if (!cancelled) setIsReady(true);
        }
      } catch (e) {
        console.warn('Error during app preparation:', e);
        if (!cancelled) setIsReady(true);
      }
    }

    prepare();

    // 에뮬/기기에서 폰트 로딩이 멈춰도 최대 6초 후에는 화면 표시
    const timeout = setTimeout(() => {
      if (!cancelled) setIsReady(true);
    }, 6000);

    return () => {
      cancelled = true;
      clearTimeout(timeout);
    };
  }, [fontsLoaded]);

  const onLayoutRootView = useCallback(async () => {
    if (isReady) {
      try {
        await ExpoSplashScreen.hideAsync();
      } catch (e) {
        console.warn('Error hiding splash screen:', e);
      }
    }
  }, [isReady]);

  // 폰트 로딩 중이거나 준비가 안 됐으면 스플래시 (실패/타임아웃 시에는 앱 표시)
  const canShowApp = (fontsLoaded && isReady) || fontError;
  if (!canShowApp) {
    return (
      <View style={styles.container}>
        <SplashScreen splashBackgroundColor={COLORS.splashBackground} />
        <StatusBar hidden />
      </View>
    );
  }

  const isWeb = Platform.OS === 'web';
  const appWidth = isWeb ? Math.min(windowWidth, WEB_APP_MAX_WIDTH) : undefined;

  return (
    <SafeAreaProvider>
      <View
        style={[styles.container, isWeb && styles.containerWeb]}
        onLayout={onLayoutRootView}
      >
        <View style={[styles.inner, isWeb && appWidth != null && { width: appWidth }]}>
          <AppNavigator />
        </View>
        <StatusBar style="auto" />
      </View>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  containerWeb: {
    alignItems: 'center',
    backgroundColor: '#f5f5f5',
  },
  inner: {
    flex: 1,
    width: '100%',
    maxWidth: WEB_APP_MAX_WIDTH,
  },
});
