import { Button, Text } from '@/components/common';
import { COLORS, ROUTES, SIZES } from '@/constants';
import { useResponsive } from '@/hooks/useResponsive';
import type { RootStackParamList } from '@/navigation/types';
import {
    bgBackground,
    createResponsiveStyles,
    flex1,
    fontSize,
    mb,
    textSecondary,
} from '@/utils/styles';
import { Ionicons } from '@expo/vector-icons';
import { useNavigation } from '@react-navigation/native';
import type { StackNavigationProp } from '@react-navigation/stack';
import React, { useState } from 'react';
import {
    KeyboardAvoidingView,
    Platform,
    ScrollView,
    StatusBar,
    TextInput,
    TouchableOpacity,
    View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

const PLACEHOLDER_GRAY = COLORS.secondary;
const UNDERLINE_BLUE = COLORS.primary;

type PasswordReconfirmNavigationProp = StackNavigationProp<
  RootStackParamList,
  'PasswordReconfirm'
>;

/** 시연용: 통과 시 사용할 비밀번호 (실제 연동 시 API 검증으로 교체) */
const DEMO_PASSWORD = 'password123';

export function PasswordReconfirmScreen() {
  const navigation = useNavigation<PasswordReconfirmNavigationProp>();
  const insets = useSafeAreaInsets();
  const topInset =
    insets.top || (Platform.OS === 'android' ? (StatusBar.currentHeight ?? 0) : 0);
  const { scale, verticalScale, fontScale } = useResponsive();

  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');

  const styles = createResponsiveStyles(
    {
      container: [flex1, bgBackground],
      scrollContent: [{ flexGrow: 1 }],
      headerContainer: [
        {
          paddingTop: Platform.OS === 'ios' ? verticalScale(40) : verticalScale(16),
          paddingBottom: scale(16),
          marginBottom: scale(16),
        },
      ],
      header: [
        {
          flexDirection: 'row' as const,
          alignItems: 'center' as const,
          justifyContent: 'center' as const,
          paddingHorizontal: scale(16),
        },
        mb(scale(SIZES.spacing.xl)),
      ],
      backButton: [
        {
          position: 'absolute' as const,
          left: scale(8),
          width: scale(24),
          height: scale(24),
          justifyContent: 'center' as const,
          alignItems: 'center' as const,
        },
      ],
      title: [
        fontSize(fontScale(SIZES.fontSize.large)),
        { color: COLORS.primary, fontWeight: 'bold' as const, textAlign: 'center' as const },
      ],
      subtitle: [
        fontSize(fontScale(SIZES.fontSize.small)),
        textSecondary,
        { textAlign: 'center' as const, paddingHorizontal: scale(24), marginTop: scale(6) },
        mb(scale(SIZES.spacing.xl)),
      ],
      form: [{ paddingHorizontal: scale(16) }],
      inputGroup: [{ marginBottom: scale(24) }],
      label: [
        fontSize(fontScale(SIZES.fontSize.normal)),
        { color: COLORS.primary },
        mb(scale(SIZES.spacing.xs)),
      ],
      passwordContainer: [
        {
          flexDirection: 'row' as const,
          alignItems: 'center' as const,
          borderBottomWidth: 1,
          borderBottomColor: UNDERLINE_BLUE,
          paddingVertical: scale(6),
        },
      ],
      passwordInput: [
        flex1,
        fontSize(fontScale(SIZES.fontSize.normal)),
        { color: COLORS.text, paddingRight: scale(8) },
      ],
      eyeIcon: [{ padding: scale(4) }],
      underlineError: [{ borderBottomColor: COLORS.error }],
      errorText: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: COLORS.error, marginTop: scale(8) },
      ],
      buttonContainer: [{ marginTop: verticalScale(SIZES.spacing.sm) }],
    },
    { scale, verticalScale, fontScale }
  );

  const handleSubmit = () => {
    setError('');
    if (!password.trim()) {
      setError('비밀번호를 입력해주세요.');
      return;
    }
    if (password !== DEMO_PASSWORD) {
      setError('비밀번호가 일치하지 않습니다. 다시 입력해주세요.');
      return;
    }
    // 통과 시: 마이페이지(내 정보 수정) 화면으로 이동. 해당 화면 없으면 일단 뒤로가기.
    navigation.navigate(ROUTES.MY_PAGE as never);
    // TODO: navigation.navigate(ROUTES.MY_PAGE) when My Page screen exists
  };

  return (
    <View
      style={[
        styles.container,
        {
          paddingTop: topInset,
          paddingLeft: insets.left,
          paddingRight: insets.right,
          paddingBottom: insets.bottom,
        },
      ]}
    >
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={flex1}
      >
        <ScrollView
          contentContainerStyle={styles.scrollContent}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={false}
        >
          <View style={styles.headerContainer}>
            <View style={styles.header}>
              <TouchableOpacity
                style={styles.backButton}
                onPress={() => navigation.goBack()}
                activeOpacity={0.7}
              >
                <Ionicons name="chevron-back" size={24} color={COLORS.primary} />
              </TouchableOpacity>
              <Text style={styles.title} fontWeight="bold">
                비밀번호 재확인
              </Text>
            </View>
            <Text style={styles.subtitle} fontWeight="regular">
              소중한 개인정보 보호를 위해 비밀번호를 다시 한 번 확인해요.
            </Text>
          </View>

          <View style={styles.form}>
            <View style={styles.inputGroup}>
              <Text style={styles.label} fontWeight="medium">
                비밀번호
              </Text>
              <View
                style={[
                  styles.passwordContainer,
                  error ? styles.underlineError : undefined,
                ]}
              >
                <TextInput
                  style={styles.passwordInput}
                  placeholder="비밀번호를 입력해주세요"
                  placeholderTextColor={PLACEHOLDER_GRAY}
                  value={password}
                  onChangeText={(text) => {
                    setPassword(text);
                    if (error) setError('');
                  }}
                  secureTextEntry={!showPassword}
                  autoCapitalize="none"
                  autoCorrect={false}
                />
                <TouchableOpacity
                  style={styles.eyeIcon}
                  onPress={() => setShowPassword(!showPassword)}
                  activeOpacity={0.7}
                >
                  <Ionicons
                    name={showPassword ? 'eye-off-outline' : 'eye-outline'}
                    size={20}
                    color={PLACEHOLDER_GRAY}
                  />
                </TouchableOpacity>
              </View>
              {error ? (
                <Text style={styles.errorText} fontWeight="regular">
                  {error}
                </Text>
              ) : null}
            </View>

            <View style={styles.buttonContainer}>
              <Button title="입력 완료" onPress={handleSubmit} variant="primary" />
            </View>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </View>
  );
}
