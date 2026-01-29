import { Text } from '@/components/common';
import { COLORS, SIZES } from '@/constants';
import { useResponsive } from '@/hooks/useResponsive';
import {
  createResponsiveStyles,
  flexRow,
  fontSize,
  mb
} from '@/utils/styles';
import { Ionicons } from '@expo/vector-icons';
import React from 'react';
import { View } from 'react-native';

interface DeviceStatus {
  batteryPercent: number;
  isOnline: boolean;
  isOperating: boolean;
}

interface DeviceStatusCardProps {
  status: DeviceStatus;
}

export function DeviceStatusCard({ status }: DeviceStatusCardProps) {
  const { scale, verticalScale, fontScale } = useResponsive();

  const styles = createResponsiveStyles(
    {
      container: [mb(verticalScale(SIZES.spacing.xl))],
      sectionTitle: [
        fontSize(fontScale(SIZES.fontSize.large)),
        { color: COLORS.text },
        mb(scale(SIZES.spacing.md)),
      ],
      statusContainer: [
        flexRow,
        {
          width: '100%',
          flexWrap: 'wrap' as const,
          gap: scale(SIZES.spacing.md),
        },
      ],
      statusChip: [
        {
          flex: 1,
          backgroundColor: COLORS.accent,
          borderRadius: scale(SIZES.borderRadius.xl),
          paddingHorizontal: scale(8),
          paddingVertical: scale(8),
          flexDirection: 'row' as const,
          alignItems: 'center' as const,
          justifyContent: 'center' as const,
          gap: scale(8),
        },
      ],
      statusText: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: COLORS.primary },
      ],
    },
    { scale, verticalScale, fontScale }
  );

  return (
    <View style={styles.container}>
      <Text style={styles.sectionTitle} fontWeight="bold">오르비는 지금</Text>
      <View style={styles.statusContainer}>
        <View style={styles.statusChip}>
          <Ionicons name="battery-charging" size={scale(20)} color={COLORS.primary} />
          <Text style={styles.statusText} fontWeight="semibold">{status.batteryPercent}%</Text>
        </View>
        <View style={styles.statusChip}>
          <Ionicons
            name={status.isOnline ? 'wifi' : 'wifi-outline'}
            size={scale(20)}
            color={COLORS.primary}
          />
          <Text style={styles.statusText} fontWeight="semibold">{status.isOnline ? '연결됨' : '연결 안됨'}</Text>
        </View>
        <View style={styles.statusChip}>
          <Ionicons name="hardware-chip" size={scale(20)} color={COLORS.primary} />
          <Text style={styles.statusText} fontWeight="semibold">{status.isOperating ? '작동중' : '대기중'}</Text>
        </View>
      </View>
    </View>
  );
}