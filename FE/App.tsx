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

// 앱이 준비될 때까지 스플래시 화면 유지
ExpoSplashScreen.preventAutoHideAsync();

export default function App() {
  const { width: windowWidth } = useWindowDimensions();
  const { hydrate } = useAuthStore();
  const [fontsLoaded] = useFonts({
    'Pretendard-Thin': require('@/assets/fonts/Pretendard-Thin.otf'),
    'Pretendard-ExtraLight': require('@/assets/fonts/Pretendard-ExtraLight.otf'),
    'Pretendard-Light': require('@/assets/fonts/Pretendard-Light.otf'),
    'Pretendard-Regular': require('@/assets/fonts/Pretendard-Regular.otf'),
    'Pretendard-Medium': require('@/assets/fonts/Pretendard-Medium.otf'),
    'Pretendard-SemiBold': require('@/assets/fonts/Pretendard-SemiBold.otf'),
    'Pretendard-Bold': require('@/assets/fonts/Pretendard-Bold.otf'),
    'Pretendard-ExtraBold': require('@/assets/fonts/Pretendard-ExtraBold.otf'),
    'Pretendard-Black': require('@/assets/fonts/Pretendard-Black.otf'),
  });

  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    async function prepare() {
      try {
        if (fontsLoaded) {
          // 최소 스플래시 표시 시간
          await new Promise(resolve => setTimeout(resolve, 2000));
          
          // 웹 환경에서 폰트가 완전히 로드될 때까지 추가 대기
          if (Platform.OS === 'web' && typeof document !== 'undefined') {
            try {
              // document.fonts.ready는 모든 폰트가 로드될 때까지 대기
              await document.fonts.ready;
              console.log('Fonts are ready on web');
              
              // 폰트 적용 후 렌더링 안정화를 위한 추가 대기
              await new Promise(resolve => setTimeout(resolve, 300));
            } catch (e) {
              console.warn('Font loading check failed:', e);
            }
          } else {
            // 네이티브 환경에서는 짧은 대기만
            await new Promise(resolve => setTimeout(resolve, 100));
          }
          
          await hydrate();
          setIsReady(true);
        }
      } catch (e) {
        console.warn('Error during app preparation:', e);
        setIsReady(true); // 에러가 나도 앱은 실행되도록
      }
    }

    prepare();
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

  // 폰트 로딩 중이거나 준비가 안 됐으면 커스텀 스플래시 표시
  if (!fontsLoaded || !isReady) {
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
