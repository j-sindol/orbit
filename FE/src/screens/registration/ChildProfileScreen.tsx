import { Button, Text } from '@/components/common';
import { COLORS, SIZES } from '@/constants';
import { ASYNC_STORAGE_KEYS } from '@/constants/keys';
import { useResponsive } from '@/hooks/useResponsive';
import { useAuthStore } from '@/store';
import type { ChildProfile } from '@/store/registrationStore';
import { useRegistrationStore } from '@/store/registrationStore';
import { childrenApi } from '@/services';
import {
  bgBackground,
  createResponsiveStyles,
  flex1,
  flexRow,
  fontSize,
  mb,
  textPrimary,
  textSecondary
} from '@/utils/styles';
import { Ionicons } from '@expo/vector-icons';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useNavigation } from '@react-navigation/native';
import React, { useState } from 'react';
import { KeyboardAvoidingView, Platform, ScrollView, StatusBar, TextInput, TouchableOpacity, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

const PRIMARY_BLUE = COLORS.primary;
const PLACEHOLDER_GRAY = COLORS.secondary;

export function ChildProfileScreen() {
  const navigation = useNavigation();
  const insets = useSafeAreaInsets();
  const topInset = insets.top || (Platform.OS === 'android' ? (StatusBar.currentHeight ?? 0) : 0);
  const { scale, verticalScale, fontScale } = useResponsive();
  const [name, setName] = useState('');
  const [birthDate, setBirthDate] = useState('');
  const [gender, setGender] = useState<'M' | 'F' | null>(null);
  const [specialNotes, setSpecialNotes] = useState('');
  const [notesTags, setNotesTags] = useState<string[]>([]);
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
      ],
      form: [
        {
          paddingHorizontal: scale(16),
        },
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
        {
          fontSize: fontScale(20),
          color: PRIMARY_BLUE,
          textAlign: 'center' as const,
        },
      ],
      label: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        textPrimary,
        mb(scale(SIZES.spacing.xs)),
      ],
      description: [
        fontSize(fontScale(SIZES.fontSize.small)),
        textSecondary,
        mb(scale(SIZES.spacing.md)),
      ],
      inputContainer: [
        {
          borderBottomWidth: 2,
          borderBottomColor: PRIMARY_BLUE,
          paddingBottom: scale(8),
        },
      ],
      input: [
        fontSize(fontScale(SIZES.fontSize.normal)),
        textPrimary,
        { paddingVertical: scale(8) },
      ],
      genderContainer: [
        flexRow,
        {
          gap: scale(SIZES.spacing.md),
          marginTop: scale(SIZES.spacing.sm),
        },
      ],
      genderOption: [
        flexRow,
        {
          alignItems: 'center' as const,
          gap: scale(8),
        },
      ],
      radioButton: [
        {
          width: scale(20),
          height: scale(20),
          borderRadius: scale(10),
          borderWidth: 2,
          borderColor: PRIMARY_BLUE,
          justifyContent: 'center' as const,
          alignItems: 'center' as const,
        },
      ],
      radioButtonSelected: [
        {
          width: scale(12),
          height: scale(12),
          borderRadius: scale(6),
          backgroundColor: PRIMARY_BLUE,
        },
      ],
      genderText: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        textPrimary,
      ],
      tagsContainer: [
        flexRow,
        {
          flexWrap: 'wrap' as const,
          gap: scale(SIZES.spacing.xs),
          marginTop: scale(SIZES.spacing.md),
        },
      ],
      tag: [
        flexRow,
        {
          backgroundColor: COLORS.accent,
          borderRadius: scale(SIZES.borderRadius.md),
          paddingHorizontal: scale(12),
          paddingVertical: scale(6),
          alignItems: 'center' as const,
          gap: scale(6),
        },
      ],
      tagText: [
        fontSize(fontScale(SIZES.fontSize.small)),
        textPrimary,
      ],
      buttonContainer: [
        {
          marginTop: verticalScale(SIZES.spacing.xl * 2),
        },
      ],
      errorText: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: COLORS.error, marginTop: scale(8) },
      ],
    },
    { scale, verticalScale, fontScale }
  );

  const handleAddNote = () => {
    const trimmedNote = specialNotes.trim();
    if (trimmedNote && !notesTags.includes(trimmedNote)) {
      setNotesTags([...notesTags, trimmedNote]);
      setSpecialNotes('');
    }
  };

  const handleRemoveNote = (noteToRemove: string) => {
    setNotesTags(notesTags.filter(note => note !== noteToRemove));
  };

  function getAgeInMonths(birthDateStr: string): number {
    const normalized = birthDateStr.replace(/-/g, '');
    const y = parseInt(normalized.slice(0, 4),10);
    const m = parseInt(normalized.slice(4, 6),10);
    const d = parseInt(normalized.slice(6, 8),10);
    const birth = new Date(y, m - 1, d);
    const today = new Date();
    return (today.getFullYear() - birth.getFullYear()) * 12 + (today.getMonth() - birth.getMonth());
  }

  function formatBirthDate(yyyymmdd: string): string {
    return `${yyyymmdd.slice(0, 4)}-${yyyymmdd.slice(4, 6)}-${yyyymmdd.slice(6, 8)}`;
  }

  const handleSave = async () => {
    if (!name.trim() || !birthDate.trim() || !gender) {
      console.log('필수 정보를 모두 입력해주세요');
      return;
    }
    if (isSubmitting) return;
    setIsSubmitting(true);

    const normalizedBirth = birthDate.replace(/\D/g, '');
    if (normalizedBirth.length !== 8) {
      setErrorMessage('생년월일은 8자리를 입력해주세요.');
      setIsSubmitting(false);
      return;
    }

    let token = accessToken;
    if (!token) {
      const refreshed = await refreshTokens();
      if (refreshed) {
        token = useAuthStore.getState().accessToken;
      }
    }
    if (!token) {
      setErrorMessage('로그인이 필요합니다');
      setIsSubmitting(false);
      return;
    }

    const birthFormatted = formatBirthDate(normalizedBirth);
    const notesPayload = notesTags.length > 0 ? notesTags.join('\n') : null;

    try {
      setErrorMessage('');
      const response = await childrenApi.createChild(token, {
        name: name.trim(),
        birth: birthFormatted,
        gender,
        notes: notesPayload,
      });

      const childProfile: ChildProfile = {
        childId: String(response.id),
        name: response.name,
        ageInMonths: getAgeInMonths(response.birth),
        gender: response.gender,
        notes: response.notes ? response.notes.split('\n').filter(Boolean) : undefined,
      };

      useRegistrationStore.getState().setChildProfileRegistered(true);
      useRegistrationStore.getState().setChildProfile(childProfile);

      try {
        await AsyncStorage.setItem(ASYNC_STORAGE_KEYS.CHILD_PROFILE_REGISTERED, 'true');
        await AsyncStorage.setItem(ASYNC_STORAGE_KEYS.CHILD_PROFILE_DATA, JSON.stringify(childProfile));
      } catch (error) {
        console.error('아이 프로필 등록 상태 저장 실패:', error);
      }

      navigation.navigate('MainTabs' as never);
    } catch (error) {
      const err = error as { status?: number; data?: unknown };
      const detail =
        err?.data && typeof err.data === 'object' && 'detail' in err.data
          ? (err.data as { detail?: string }).detail
          : null;
      if (err?.status === 400 && detail === 'Device not linked') {
        setErrorMessage('기기 등록이 필요합니다');
      } else {
        setErrorMessage('아이 프로필 등록에 실패했습니다. 다시 시도해주세요.');
      }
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
              <TouchableOpacity style={styles.backButton} onPress={() => navigation.navigate('MainTabs' as never)}>
                <Ionicons name="chevron-back" size={24} color="#000" />
              </TouchableOpacity>
              <Text style={styles.title} fontWeight="bold">아이 프로필</Text>
            </View>
          </View>

          <View style={styles.form}>
            {/* 이름 */}
            <View style={mb(verticalScale(SIZES.spacing.lg))}>
              <Text style={styles.label} fontWeight="medium">이름</Text>
              <View style={styles.inputContainer}>
                <TextInput
                  style={styles.input}
                  placeholder="자녀의 이름을 입력해주세요."
                  placeholderTextColor={PLACEHOLDER_GRAY}
                  value={name}
                  onChangeText={setName}
                />
              </View>
            </View>

            {/* 생년월일 */}
            <View style={mb(verticalScale(SIZES.spacing.lg))}>
              <Text style={styles.label} fontWeight="medium">생년월일</Text>
              <Text style={styles.description} fontWeight="regular">
                아이의 생년월일 8자리를 입력해주세요.
              </Text>
              <View style={styles.inputContainer}>
                <TextInput
                  style={styles.input}
                  placeholder="ex) 20241211"
                  placeholderTextColor={PLACEHOLDER_GRAY}
                  value={birthDate}
                  onChangeText={setBirthDate}
                  keyboardType="number-pad"
                  maxLength={8}
                />
              </View>
            </View>

            {/* 성별 */}
            <View style={mb(verticalScale(SIZES.spacing.lg))}>
              <Text style={styles.label} fontWeight="medium">성별</Text>
              <Text style={styles.description} fontWeight="regular">
                아이의 성별을 선택해주세요
              </Text>
              <View style={styles.genderContainer}>
                <TouchableOpacity
                  style={styles.genderOption}
                  onPress={() => setGender('M')}
                >
                  <View style={styles.radioButton}>
                    {gender === 'M' && <View style={styles.radioButtonSelected} />}
                  </View>
                  <Text style={styles.genderText} fontWeight="regular">남아</Text>
                </TouchableOpacity>
                <TouchableOpacity
                  style={styles.genderOption}
                  onPress={() => setGender('F')}
                >
                  <View style={styles.radioButton}>
                    {gender === 'F' && <View style={styles.radioButtonSelected} />}
                  </View>
                  <Text style={styles.genderText} fontWeight="regular">여아</Text>
                </TouchableOpacity>
              </View>
            </View>

            {/* 특이사항 */}
            <View style={mb(verticalScale(SIZES.spacing.lg))}>
              <Text style={styles.label} fontWeight="medium">특이사항</Text>
              <Text style={styles.description} fontWeight="regular">
                아이의 특이사항을 입력해주세요.
              </Text>
              <View style={styles.inputContainer}>
                <TextInput
                  style={styles.input}
                  placeholder="특이사항을 입력하고 엔터를 눌러주세요"
                  placeholderTextColor={PLACEHOLDER_GRAY}
                  value={specialNotes}
                  onChangeText={setSpecialNotes}
                  onSubmitEditing={handleAddNote}
                  returnKeyType="done"
                />
              </View>
              {/* 태그 표시 */}
              {notesTags.length > 0 && (
                <View style={styles.tagsContainer}>
                  {notesTags.map((note, index) => (
                    <View key={index} style={styles.tag}>
                      <Text style={styles.tagText} fontWeight="medium">{note}</Text>
                      <TouchableOpacity onPress={() => handleRemoveNote(note)}>
                        <Ionicons name="close-circle" size={scale(16)} color={PRIMARY_BLUE} />
                      </TouchableOpacity>
                    </View>
                  ))}
                </View>
              )}
            </View>

            {/* 저장 버튼 */}
            <View style={styles.buttonContainer}>
              <Button
                title="아이 프로필 저장"
                onPress={handleSave}
                variant="primary"
                disabled={isSubmitting}
                loading={isSubmitting}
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
