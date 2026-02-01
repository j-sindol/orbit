import { Text } from '@/components/common';
import { COLORS, FONTS, SIZES } from '@/constants';
import { useResponsive } from '@/hooks/useResponsive';
import {
  alignCenter,
  cardShadow,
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
      timelineCard: [
        {
          backgroundColor: '#FFFFFF',
          borderRadius: scale(20),
          padding: scale(SIZES.spacing.md),
          marginBottom: scale(SIZES.spacing.md),
          borderWidth: 2,
          borderColor: COLORS.accent,
        },
        cardShadow,
      ],
      timelineCardContent: [
        flexRow,
        alignCenter,
        {
          gap: scale(12),
        },
      ],
      timelineTextContainer: [
        {
          flex: 1,
        },
      ],
      timelineEventTime: [
        fontSize(fontScale(SIZES.fontSize.normal)),
        {
          color: COLORS.secondary,
          marginBottom: scale(4),
          fontFamily: FONTS.reportHandwriting,
          fontWeight: '600' as const,
        },
      ],
      timelineEventText: [
        fontSize(fontScale(SIZES.fontSize.large)),
        {
          color: COLORS.text,
          lineHeight: fontScale(SIZES.fontSize.large) * 1.4,
          fontFamily: FONTS.reportHandwriting,
          fontWeight: '600' as const,
        },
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
          <View key={`${evt.hour}-${index}`} style={styles.timelineCard}>
            <View style={styles.timelineCardContent}>
              <View style={styles.timelineTextContainer}>
                <Text style={styles.timelineEventTime}>{evt.hour}</Text>
                <Text style={styles.timelineEventText}>{evt.text}</Text>
              </View>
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