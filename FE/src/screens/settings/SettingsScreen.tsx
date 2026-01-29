import { Button, Text } from '@/components/common';
import { ROUTES } from '@/constants';
import { useResponsive } from '@/hooks/useResponsive';
import { useRegistrationStore } from '@/store/registrationStore';
import { bgBackground, createResponsiveStyles, flex1, fontSize } from '@/utils/styles';
import { useNavigation } from '@react-navigation/native';
import React from 'react';
import { View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

export function SettingsScreen() {
  const navigation = useNavigation();
  const { scale, verticalScale, fontScale } = useResponsive();

  const styles = createResponsiveStyles(
    {
      container: [flex1, bgBackground],
      content: {
        flex: 1,
        padding: scale(24),
        justifyContent: 'center' as const,
        alignItems: 'center' as const,
      },
      title: [fontSize(fontScale(18)), { marginBottom: verticalScale(24) }],
    },
    { scale, verticalScale, fontScale }
  );

  const handleResetRegistration = async () => {
    await useRegistrationStore.getState().resetRegistrationState();
    navigation.navigate(ROUTES.HOME as never);
  };

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.content}>
        <Text style={styles.title} fontWeight="bold">설정</Text>
        <Button title="등록 초기화 (시연용)" onPress={handleResetRegistration} variant="primary" />
      </View>
    </SafeAreaView>
  );
}
