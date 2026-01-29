import { Text } from '@/components/common';
import { COLORS, SIZES } from '@/constants';
import { useResponsive } from '@/hooks/useResponsive';
import {
    alignCenter,
    center,
    createResponsiveStyles,
    flexRow,
    fontSize,
    justifyBetween,
    mb,
    py,
} from '@/utils/styles';
import { Ionicons } from '@expo/vector-icons';
import React, { useEffect, useState } from 'react';
import { View } from 'react-native';

interface TimelineSectionProps {
  isFullyRegistered: boolean;
}

export function TimelineSection({ isFullyRegistered }: TimelineSectionProps) {
  const { scale, verticalScale, fontScale } = useResponsive();
  const [currentTime, setCurrentTime] = useState('');

  // 현재 시간 표시
  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      const hours = now.getHours();
      const minutes = now.getMinutes();
      const period = hours < 12 ? 'AM' : 'PM';
      const displayHours = hours % 12 || 12;
      setCurrentTime(`(${period} ${displayHours}시 ${minutes}분 기준)`);
    };

    updateTime();
    const interval = setInterval(updateTime, 60000); // 1분마다 업데이트

    return () => clearInterval(interval);
  }, []);

  const styles = createResponsiveStyles(
    {
      container: [],
      header: [flexRow, justifyBetween, alignCenter, mb(scale(SIZES.spacing.md))],
      sectionTitle: [
        fontSize(fontScale(SIZES.fontSize.large)),
        { color: COLORS.primary },
      ],
      timeText: [fontSize(fontScale(SIZES.fontSize.small)), { color: COLORS.secondary }],
      emptyTimeline: [center, py(verticalScale(SIZES.spacing.xl * 2))],
      emptyText: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: COLORS.secondary, textAlign: 'center' as const },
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
    },
    { scale, verticalScale, fontScale }
  );

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.sectionTitle} fontWeight="bold">타임라인</Text>
        <Text style={styles.timeText}>{currentTime}</Text>
      </View>
      {isFullyRegistered ? (
        <View style={styles.emptyTimeline}>
          <Ionicons name="time-outline" size={scale(48)} color={COLORS.secondary} />
          <Text style={styles.emptyText}>아직 생성된 타임라인이 없습니다.</Text>
        </View>
      ) : (
        <View style={styles.lockedOverlay}>
          <Ionicons name="lock-closed" size={scale(24)} color={COLORS.secondary} />
        </View>
      )}
    </View>
  );
}