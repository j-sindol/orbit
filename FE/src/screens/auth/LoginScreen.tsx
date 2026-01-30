// src/screens/auth/LoginScreen.tsx
import { Text } from '@/components/common';
import { useResponsive } from '@/hooks/useResponsive';
import type { RootStackParamList } from '@/navigation/types';
import { useAuthStore } from '@/store';
import { loginSchema, type LoginFormData } from '@/utils/validation';
import { Ionicons } from '@expo/vector-icons';
import { yupResolver } from '@hookform/resolvers/yup';
import { useNavigation } from '@react-navigation/native';
import type { StackNavigationProp } from '@react-navigation/stack';
import React, { useMemo, useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import {
    KeyboardAvoidingView,
    Platform,
    ScrollView,
    StatusBar,
    StyleSheet,
    TextInput,
    TouchableOpacity,
    View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

type LoginScreenNavigationProp = StackNavigationProp<RootStackParamList, 'Login'>;

const PRIMARY_BLUE = '#1A499C';
const PLACEHOLDER_GRAY = '#999999';
const UNDERLINE_BLUE = '#1A499C';
const ERROR_RED = '#FF0000';

export function LoginScreen() {
  const navigation = useNavigation<LoginScreenNavigationProp>();
  const [showPassword, setShowPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const insets = useSafeAreaInsets();
  const topInset = insets.top || (Platform.OS === 'android' ? (StatusBar.currentHeight ?? 0) : 0);

  const { scale, verticalScale, fontScale } = useResponsive();
  const { login } = useAuthStore();

  const {
    control,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormData>({
    resolver: yupResolver(loginSchema),
    mode: 'onChange',
    defaultValues: {
      email: '',
      password: '',
    },
  });

  const onSubmit = async (data: LoginFormData) => {
    setApiError(null);
    setIsSubmitting(true);
    try {
      await login(data.email, data.password);
      navigation.navigate('MainTabs', undefined);
    } catch (error) {
      setApiError('로그인에 실패했습니다. 이메일/비밀번호를 확인해주세요.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const onTempLogin = () => {
    console.log('[개발용] 메인화면으로 이동');
    navigation.navigate('MainTabs', undefined);
  }

  const styles = useMemo(
    () =>
      StyleSheet.create({
        container: {
          flex: 1,
          backgroundColor: '#FFFFFF',
        },
        keyboardView: {
          flex: 1,
        },
        scrollContent: {
          flexGrow: 1,
        },
        headerContainer: {
          paddingTop: Platform.OS === 'ios' ? verticalScale(40) : verticalScale(16),
          paddingBottom: scale(16),
          marginBottom: scale(32),
        },
        header: {
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'center',
          paddingHorizontal: scale(16),
        },
        title: {
          fontSize: fontScale(20),
          color: PRIMARY_BLUE,
          textAlign: 'center',
        },
        inputGroup: {
          marginBottom: scale(32),
        },
        label: {
          fontSize: fontScale(14),
          color: PRIMARY_BLUE,
          marginBottom: scale(8),
        },
        input: {
          fontSize: fontScale(16),
          color: '#000000',
          paddingVertical: scale(8),
          paddingHorizontal: 0,
        },
        passwordContainer: {
          flexDirection: 'row',
          alignItems: 'center',
        },
        passwordInput: {
          flex: 1,
          marginRight: 8,
        },
        eyeIcon: {
          padding: 4,
          marginLeft: 4,
        },
        underline: {
          height: 1,
          backgroundColor: UNDERLINE_BLUE,
          marginTop: 4,
        },
        underlineError: {
          backgroundColor: ERROR_RED,
        },
        errorText: {
          fontSize: fontScale(12),
          color: ERROR_RED,
          marginTop: scale(4),
        },
        apiErrorContainer: {
          minHeight: scale(20),
          marginTop: scale(8),
        },
        loginButton: {
          backgroundColor: PRIMARY_BLUE,
          borderRadius: scale(8),
          height: scale(50),
          justifyContent: 'center',
          alignItems: 'center',
          marginTop: scale(24),
        },
        loginButtonDisabled: {
          opacity: 0.6,
        },
        loginButtonText: {
          color: '#FFFFFF',
          fontSize: fontScale(16),
        },
        tempButton: {
          backgroundColor: '#FFA500',
          borderRadius: scale(8),
          height: scale(50),
          justifyContent: 'center',
          alignItems: 'center',
          marginTop: scale(16),
        },
        tempButtonText: {
          color: '#FFFFFF',
          fontSize: fontScale(16),
        },
        footer: {
          flexDirection: 'row',
          justifyContent: 'center',
          alignItems: 'center',
          marginTop: scale(24),
          marginBottom: scale(40),
        },
        footerText: {
          fontSize: fontScale(14),
          color: '#000000',
        },
        linkText: {
          fontSize: fontScale(14),
          color: PRIMARY_BLUE,
        },
        form: {
          paddingHorizontal: scale(16),
        },
      }),
    [scale, verticalScale, fontScale]
  );

  return (
    <View style={[styles.container, { paddingTop: topInset, paddingLeft: insets.left, paddingRight: insets.right, paddingBottom: insets.bottom }]}>
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={styles.keyboardView}
      >
        <ScrollView
          contentContainerStyle={styles.scrollContent}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={true}
        >
          <View style={styles.headerContainer}>
            <View style={styles.header}>
              <Text style={styles.title} fontWeight="bold">로그인</Text>
            </View>
          </View>

          <View style={styles.form}>
            <View style={styles.inputGroup}>
              <Text style={styles.label} fontWeight="medium">이메일</Text>
              <Controller
                control={control}
                name="email"
                render={({ field: { onChange, value } }) => (
                  <>
                    <TextInput
                      style={styles.input}
                      placeholder="이메일을 입력해주세요."
                      placeholderTextColor={PLACEHOLDER_GRAY}
                      value={value}
                      onChangeText={onChange}
                      keyboardType="email-address"
                      autoCapitalize="none"
                      autoComplete="email"
                    />
                    <View style={[styles.underline, errors.email && styles.underlineError]} />
                  </>
                )}
              />
              {errors.email?.message && <Text style={styles.errorText} fontWeight="regular">{errors.email.message}</Text>}
            </View>

            <View style={styles.inputGroup}>
              <Text style={styles.label} fontWeight="medium">비밀번호</Text>
              <Controller
                control={control}
                name="password"
                render={({ field: { onChange, value } }) => (
                  <>
                    <View style={styles.passwordContainer}>
                      <TextInput
                        style={[styles.input, styles.passwordInput]}
                        placeholder="비밀번호를 입력해주세요."
                        placeholderTextColor={PLACEHOLDER_GRAY}
                        value={value}
                        onChangeText={onChange}
                        secureTextEntry={!showPassword}
                        autoCapitalize="none"
                      />
                      <TouchableOpacity
                        style={styles.eyeIcon}
                        onPress={() => setShowPassword(!showPassword)}
                      >
                        <Ionicons
                          name={showPassword ? 'eye-off-outline' : 'eye-outline'}
                          size={20}
                          color={PLACEHOLDER_GRAY}
                        />
                      </TouchableOpacity>
                    </View>
                    <View style={[styles.underline, errors.password && styles.underlineError]} />
                  </>
                )}
              />
              {errors.password?.message && <Text style={styles.errorText} fontWeight="regular">{errors.password.message}</Text>}
            </View>

            <View style={styles.apiErrorContainer}>
              {apiError ? (
                <Text style={styles.errorText} fontWeight="regular">{apiError}</Text>
              ) : null}
            </View>
            {/* 로그인 버튼 */}
            <TouchableOpacity
              style={[styles.loginButton, isSubmitting && styles.loginButtonDisabled]}
              onPress={handleSubmit(onSubmit)}
              disabled={isSubmitting}
            >
              <Text style={styles.loginButtonText} fontWeight="medium">로그인</Text>
            </TouchableOpacity>

            {/* 개발용: 메인 화면으로 바로 이동 버튼 */}
            {__DEV__ && (
              <TouchableOpacity style={styles.tempButton} onPress={onTempLogin}>
                <Text style={styles.tempButtonText} fontWeight="medium">[개발용] 메인 화면으로 이동</Text>
              </TouchableOpacity>
            )}

            {/* Footer */}
            <View style={styles.footer}>
              <Text style={styles.footerText} fontWeight="regular">아직 계정이 없으신가요? </Text>
              <TouchableOpacity onPress={() => navigation.navigate('Register')}>
                <Text style={styles.linkText} fontWeight="medium">회원가입</Text>
              </TouchableOpacity>
            </View>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </View>
  );
}


