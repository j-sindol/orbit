import { Text } from '@/components/common';
import { COLORS, ROUTES, SIZES } from '@/constants';
import { useResponsive } from '@/hooks/useResponsive';
import { resetToLogin } from '@/navigation/rootNavigation';
import { useAuthStore } from '@/store';
import { useRegistrationStore } from '@/store/registrationStore';
import {
  bgBackground,
  createResponsiveStyles,
  flex1,
  fontSize,
  px,
  py,
} from '@/utils/styles';
import { Ionicons } from '@expo/vector-icons';
import { CommonActions, useNavigation } from '@react-navigation/native';
import React, { useState } from 'react';
import {
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StatusBar,
  TouchableOpacity,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

type ConfirmType = 'logout' | 'withdrawal' | null;

export function SettingsScreen() {
  const navigation = useNavigation();
  const insets = useSafeAreaInsets();
  const safeTop =
    insets.top || (Platform.OS === 'android' ? (StatusBar.currentHeight ?? 0) : 0);
  const { scale, verticalScale, fontScale } = useResponsive();

  const [confirmModal, setConfirmModal] = useState<ConfirmType>(null);

  const { deviceInfo, syncChildProfileFromServer } = useRegistrationStore();
  const accessToken = useAuthStore((s) => s.accessToken);
  const refreshTokens = useAuthStore((s) => s.refreshTokens);

  const styles = createResponsiveStyles(
    {
      container: [flex1, bgBackground],
      scrollContent: [
        px(scale(SIZES.spacing.lg)),
        { paddingTop: verticalScale(SIZES.spacing.md), paddingBottom: scale(SIZES.spacing.lg) },
      ],
      scrollView: [flex1],
      bottomSection: [
        {
          paddingHorizontal: scale(SIZES.spacing.lg),
          paddingTop: scale(SIZES.spacing.md),
          paddingBottom: insets.bottom || scale(SIZES.spacing.md),
          backgroundColor: COLORS.background,
          borderTopWidth: 1,
          borderTopColor: COLORS.secondary + '10',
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
      backButton: [
        {
          position: 'absolute' as const,
          left: 0,
          width: scale(24),
          height: scale(24),
          justifyContent: 'center' as const,
          alignItems: 'center' as const,
        },
      ],
      headerTitle: [
        fontSize(fontScale(20)),
        { color: COLORS.primary, fontWeight: 'bold' as const, textAlign: 'center' as const },
      ],
      sectionTitle: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: COLORS.primary, fontWeight: 'bold' as const },
        { marginBottom: scale(SIZES.spacing.sm), marginTop: scale(SIZES.spacing.lg) },
      ],
      sectionFirst: [{ marginTop: 0 }],
      sectionTitleRobot: [{ marginTop: scale(SIZES.spacing.xl * 1.5) }],
      row: [
        {
          flexDirection: 'row' as const,
          alignItems: 'center' as const,
          paddingVertical: scale(SIZES.spacing.md),
          paddingHorizontal: scale(SIZES.spacing.sm),
          borderBottomWidth: 1,
          borderBottomColor: COLORS.secondary + '20',
        },
      ],
      rowIcon: [{ marginRight: scale(SIZES.spacing.md) }],
      rowText: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: COLORS.text, flex: 1 },
      ],
      rowArrow: {},
      robotInfo: [
        {
          flexDirection: 'row' as const,
          paddingVertical: scale(SIZES.spacing.md),
          paddingHorizontal: scale(SIZES.spacing.sm),
          paddingLeft: scale(SIZES.spacing.xl * 2.1),
          borderBottomWidth: 1,
          borderBottomColor: COLORS.secondary + '20',
          justifyContent: 'center' as const,
          gap: scale(SIZES.spacing.xl * 1.5),
        },
      ],
      robotColumn: [
        {
          minWidth: scale(85),
          alignItems: 'flex-start' as const,
        },
      ],
      robotColumnInner: [
        { gap: scale(SIZES.spacing.xs), alignItems: 'flex-start' as const },
      ],
      robotLabel: [
        fontSize(fontScale(SIZES.fontSize.xsmall)),
        { color: COLORS.secondary },
      ],
      robotValue: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: COLORS.text },
      ],
      actions: [
        {
          flexDirection: 'row' as const,
          justifyContent: 'center' as const,
          alignItems: 'center' as const,
          gap: scale(SIZES.spacing.lg),
          paddingVertical: scale(SIZES.spacing.sm),
        },
      ],
      logoutButton: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: COLORS.primary, textAlign: 'center' as const },
        py(scale(SIZES.spacing.sm)),
      ],
      withdrawalButton: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: COLORS.error, textAlign: 'center' as const },
        py(scale(SIZES.spacing.sm)),
      ],
      debugSection: [
        { marginTop: scale(SIZES.spacing.sm) },
      ],
      debugButton: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: COLORS.secondary, textAlign: 'center' as const },
        py(scale(SIZES.spacing.xs)),
      ],
      modalOverlay: [
        flex1,
        { justifyContent: 'center' as const, alignItems: 'center' as const, backgroundColor: 'rgba(0,0,0,0.4)' },
      ],
      modalBox: [
        {
          backgroundColor: COLORS.background,
          borderRadius: scale(SIZES.borderRadius.lg),
          padding: scale(SIZES.spacing.xl),
          marginHorizontal: scale(SIZES.spacing.xl),
          minWidth: 280,
        },
      ],
      modalMessage: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: COLORS.text, textAlign: 'center' as const },
        { marginBottom: scale(SIZES.spacing.xl) },
      ],
      modalRow: [
        {
          flexDirection: 'row' as const,
          gap: scale(SIZES.spacing.md),
          justifyContent: 'center' as const,
        },
      ],
      modalButton: [
        {
          paddingVertical: scale(SIZES.spacing.md),
          paddingHorizontal: scale(SIZES.spacing.xl),
          borderRadius: scale(SIZES.borderRadius.md),
          minWidth: 100,
          alignItems: 'center' as const,
        },
      ],
      modalButtonCancel: [{ backgroundColor: COLORS.secondary + '25' }],
      modalButtonConfirm: [{ backgroundColor: COLORS.primary }],
      modalButtonTextCancel: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: COLORS.text },
      ],
      modalButtonTextConfirm: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: COLORS.background },
      ],
    },
    { scale, verticalScale, fontScale }
  );

  const handleLogoutPress = () => setConfirmModal('logout');
  const handleWithdrawalPress = () => setConfirmModal('withdrawal');
  const closeModal = () => setConfirmModal(null);

  const handleConfirm = async () => {
    if (confirmModal !== 'logout' && confirmModal !== 'withdrawal') return;
    const action = confirmModal;
    closeModal();

    try {
      if (action === 'logout') {
        await useAuthStore.getState().logout();
      }
      if (action === 'withdrawal') {
        await useAuthStore.getState().withdraw();
      }
    } catch (e) {
      console.error(action === 'logout' ? '로그아웃 처리 실패' : '회원탈퇴 처리 실패', e);
    }
    setTimeout(() => resetToLogin(),0);
  };

  const handleMyPage = () => {
    navigation.dispatch(
      CommonActions.navigate({ name: ROUTES.PASSWORD_RECONFIRM })
    );
  };

  const handleChildProfile = async () => {
    let token = accessToken;
    if (!token) {
      const ok = await refreshTokens();
      if (ok) token = useAuthStore.getState().accessToken;
    }
    if (token) {
      try {
        await syncChildProfileFromServer(token);
      } catch (_) {}
    }
    navigation.navigate(ROUTES.CHILD_PROFILE as never);
  };

  const handleResetRegistration = async () => {
    await useRegistrationStore.getState().resetRegistrationState();
    navigation.navigate(ROUTES.HOME as never);
  };

  const modalMessage =
    confirmModal === 'logout'
      ? '로그아웃 하시겠습니까?'
      : confirmModal === 'withdrawal'
        ? '정말 탈퇴하시겠습니까?'
        : '';

  return (
    <View
      style={[
        styles.container,
        { paddingTop: safeTop, paddingLeft: insets.left, paddingRight: insets.right },
      ]}
    >
      <ScrollView
        style={styles.scrollView}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.headerContainer}>
          <View style={styles.header}>
            <TouchableOpacity
              style={styles.backButton}
              onPress={() => navigation.goBack()}
              activeOpacity={0.7}
            >
              <Ionicons name="chevron-back" size={24} color="#000" />
            </TouchableOpacity>
            <Text style={styles.headerTitle}>프로필 및 설정</Text>
          </View>
        </View>

        <Text style={[styles.sectionTitle, styles.sectionFirst]} fontWeight="bold">
          프로필
        </Text>
        <TouchableOpacity style={styles.row} onPress={handleMyPage} activeOpacity={0.7}>
          <View style={styles.rowIcon}>
            <Ionicons name="person-outline" size={scale(22)} color={COLORS.primary} />
          </View>
          <Text style={styles.rowText}>마이 페이지</Text>
          <Ionicons name="chevron-forward" size={scale(20)} color={COLORS.secondary} />
        </TouchableOpacity>
        <TouchableOpacity style={styles.row} onPress={handleChildProfile} activeOpacity={0.7}>
          <View style={styles.rowIcon}>
            <Ionicons name="person-circle-outline" size={scale(22)} color={COLORS.primary} />
          </View>
          <Text style={styles.rowText}>아이 프로필</Text>
          <Ionicons name="chevron-forward" size={scale(20)} color={COLORS.secondary} />
        </TouchableOpacity>

        <Text style={[styles.sectionTitle, styles.sectionTitleRobot]} fontWeight="bold">
          로봇 정보
        </Text>
        <View style={styles.robotInfo}>
          <View style={styles.robotColumn}>
            <View style={styles.robotColumnInner}>
              <Text style={styles.robotLabel}>시리얼 넘버</Text>
              <Text style={styles.robotValue}>{deviceInfo?.serial_no ?? '-'}</Text>
            </View>
          </View>
          <View style={styles.robotColumn}>
            <View style={styles.robotColumnInner}>
              <Text style={styles.robotLabel}>이름</Text>
              <Text style={styles.robotValue}>{deviceInfo?.model_name ?? '-'}</Text>
            </View>
          </View>
          <View style={styles.robotColumn}>
            <View style={styles.robotColumnInner}>
              <Text style={styles.robotLabel}>버전</Text>
              <Text style={styles.robotValue}>{deviceInfo?.firmware_version ?? '-'}</Text>
            </View>
          </View>
        </View>
      </ScrollView>

      <View style={styles.bottomSection}>
        <View style={styles.actions}>
          <TouchableOpacity onPress={handleLogoutPress} activeOpacity={0.7}>
            <Text style={styles.logoutButton} fontWeight="medium">
              로그아웃
            </Text>
          </TouchableOpacity>
          <TouchableOpacity onPress={handleWithdrawalPress} activeOpacity={0.7}>
            <Text style={styles.withdrawalButton} fontWeight="medium">
              회원탈퇴
            </Text>
          </TouchableOpacity>
        </View>
        <View style={styles.debugSection}>
          <TouchableOpacity onPress={handleResetRegistration} activeOpacity={0.7}>
            <Text style={styles.debugButton}>등록 초기화 (시연용)</Text>
          </TouchableOpacity>
        </View>
      </View>

      <Modal
        visible={confirmModal !== null}
        transparent
        animationType="fade"
        onRequestClose={closeModal}
      >
        <Pressable style={styles.modalOverlay} onPress={closeModal}>
          <Pressable style={styles.modalBox} onPress={(e) => e.stopPropagation()}>
            <Text style={styles.modalMessage}>{modalMessage}</Text>
            <View style={styles.modalRow}>
              <TouchableOpacity
                style={[styles.modalButton, styles.modalButtonCancel]}
                onPress={closeModal}
                activeOpacity={0.7}
              >
                <Text style={styles.modalButtonTextCancel}>아니오</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.modalButton, styles.modalButtonConfirm]}
                onPress={handleConfirm}
                activeOpacity={0.7}
              >
                <Text style={styles.modalButtonTextConfirm}>예</Text>
              </TouchableOpacity>
            </View>
          </Pressable>
        </Pressable>
      </Modal>
    </View>
  );
}
