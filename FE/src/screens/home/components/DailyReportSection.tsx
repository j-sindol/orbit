import { Text } from '@/components/common';
import { COLORS, SIZES } from '@/constants';
import { useResponsive } from '@/hooks/useResponsive';
import {
  cardShadow,
  center,
  createResponsiveStyles,
  fontSize,
  mb,
  py,
} from '@/utils/styles';
import { Ionicons } from '@expo/vector-icons';
import React from 'react';
import { ActivityIndicator, TouchableOpacity, View } from 'react-native';

interface DailyReportSectionProps {
  isFullyRegistered: boolean;
  isLoading: boolean;
  report: string | null;
  onGenerate: () => void;
}

export function DailyReportSection({
  isFullyRegistered,
  isLoading,
  report,
  onGenerate,
}: DailyReportSectionProps) {
  const { scale, verticalScale, fontScale } = useResponsive();

  const styles = createResponsiveStyles(
    {
      container: [mb(verticalScale(SIZES.spacing.xl))],
      sectionTitle: [
        fontSize(fontScale(SIZES.fontSize.large)),
        { color: COLORS.text },
        mb(scale(SIZES.spacing.md)),
      ],
      reportCard: [
        {
          backgroundColor: COLORS.primary,
          borderRadius: scale(SIZES.borderRadius.lg),
          padding: scale(SIZES.spacing.lg),
          minHeight: scale(100),
          ...cardShadow,
        },
      ],
      reportButton: [center, py(scale(SIZES.spacing.xl))],
      reportButtonText: [
        fontSize(fontScale(SIZES.fontSize.large)),
        { color: COLORS.background },
      ],
      reportContent: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        {
          color: COLORS.background,
          lineHeight: fontScale(22),
        },
      ],
      lockedOverlay: [
        center,
        py(scale(SIZES.spacing.xl)),
        {
          backgroundColor: COLORS.secondary + '10',
          borderRadius: scale(SIZES.borderRadius.lg),
        },
      ],
      lockedText: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: COLORS.secondary, textAlign: 'center' as const },
        { marginTop: scale(SIZES.spacing.sm) },
      ],
      loadingContainer: [center, py(scale(SIZES.spacing.lg))],
    },
    { scale, verticalScale, fontScale }
  );

  return (
    <View style={styles.container}>
      <Text style={styles.sectionTitle} fontWeight="bold">오늘의 탐사 일지</Text>
      {isFullyRegistered ? (
        <View style={styles.reportCard}>
          {isLoading ? (
            <View style={styles.loadingContainer}>
              <ActivityIndicator size="large" color={COLORS.background} />
              <Text style={[styles.reportContent, { marginTop: scale(SIZES.spacing.sm) }]}>
                리포트를 생성하고 있습니다...
              </Text>
            </View>
          ) : report ? (
            <Text style={styles.reportContent}>{report}</Text>
          ) : (
            <TouchableOpacity
              style={styles.reportButton}
              onPress={onGenerate}
              activeOpacity={0.7}
            >
              <Text style={styles.reportButtonText} fontWeight="semibold">탐사 리포트 생성</Text>
            </TouchableOpacity>
          )}
        </View>
      ) : (
        <View style={styles.lockedOverlay}>
          <Ionicons name="lock-closed" size={scale(24)} color={COLORS.secondary} />
        </View>
      )}
    </View>
  );
}