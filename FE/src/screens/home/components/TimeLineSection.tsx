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

export interface TimelineEvent {
  hour: string;
  text: string;
}

interface TimelineSectionProps {
  isFullyRegistered: boolean;
  /** 리포트 탭 등에서 해당 날짜 타임라인 이벤트 전달 시 표시 */
  events?: TimelineEvent[];
  /** 기준 시간 캡션 표시 여부. 홈: true(오늘 기준 몇 개 생겼는지), 리포트 탭: false(이미 지난 일) */
  showTimeCaption?: boolean;
}

export function TimelineSection({
  isFullyRegistered,
  events,
  showTimeCaption = true,
}: TimelineSectionProps) {
  const { scale, verticalScale, fontScale } = useResponsive();
  const [currentTime, setCurrentTime] = useState('');

  useEffect(() => {
    if (!showTimeCaption) return;
    const updateTime = () => {
      const now = new Date();
      const hours = now.getHours();
      const minutes = now.getMinutes();
      const period = hours < 12 ? 'AM' : 'PM';
      const displayHours = hours % 12 || 12;
      setCurrentTime(`(${period} ${displayHours}시 ${minutes}분 기준)`);
    };
    updateTime();
    const interval = setInterval(updateTime, 60000);
    return () => clearInterval(interval);
  }, [showTimeCaption]);

  const styles = createResponsiveStyles(
    {
      container: [],
      header: [flexRow, justifyBetween, alignCenter, mb(scale(SIZES.spacing.md))],
      headerNoCaption: [mb(scale(SIZES.spacing.md))],
      sectionTitle: [
        fontSize(fontScale(SIZES.fontSize.large)),
        { color: COLORS.text },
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
      timelineItem: [
        {
          flexDirection: 'row' as const,
          marginBottom: scale(SIZES.spacing.md),
          alignItems: 'flex-start' as const,
        },
      ],
      timelineDot: [
        {
          width: scale(12),
          height: scale(12),
          borderRadius: scale(6),
          backgroundColor: COLORS.primary,
          marginTop: scale(6),
          marginRight: scale(12),
        },
      ],
      timelineEventBox: [
        {
          flex: 1,
          backgroundColor: COLORS.accent,
          borderRadius: scale(SIZES.borderRadius.md),
          padding: scale(SIZES.spacing.md),
        },
      ],
      timelineEventText: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: COLORS.text },
      ],
      timelineEventHour: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: COLORS.secondary, marginTop: scale(4) },
      ],
    },
    { scale, verticalScale, fontScale }
  );

  const hasEvents = events != null && events.length > 0;

  return (
    <View style={styles.container}>
      <View style={showTimeCaption ? styles.header : styles.headerNoCaption}>
        <Text style={styles.sectionTitle} fontWeight="bold">
          타임라인
        </Text>
        {showTimeCaption && <Text style={styles.timeText}>{currentTime}</Text>}
      </View>
      {!isFullyRegistered ? (
        <View style={styles.lockedOverlay}>
          <Ionicons name="lock-closed" size={scale(24)} color={COLORS.secondary} />
        </View>
      ) : hasEvents ? (
        events.map((evt, index) => (
          <View key={`${evt.hour}-${index}`} style={styles.timelineItem}>
            <View style={styles.timelineDot} />
            <View style={styles.timelineEventBox}>
              <Text style={styles.timelineEventText}>{evt.text}</Text>
              <Text style={styles.timelineEventHour}>{evt.hour}</Text>
            </View>
          </View>
        ))
      ) : (
        <View style={styles.emptyTimeline}>
          <Ionicons name="time-outline" size={scale(48)} color={COLORS.secondary} />
          <Text style={styles.emptyText}>아직 생성된 타임라인이 없습니다.</Text>
        </View>
      )}
    </View>
  );
}
