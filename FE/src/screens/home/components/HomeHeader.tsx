import { Text } from '@/components/common';
import { COLORS, SIZES } from '@/constants';
import { useResponsive } from '@/hooks/useResponsive';
import {
    createResponsiveStyles,
    fontSize,
    mb,
    mt,
} from '@/utils/styles';
import React from 'react';
import { View } from 'react-native';

interface HomeHeaderProps {
  nickname: string;
  hasDevice?: boolean;
  hasChildProfile?: boolean;
}

export function HomeHeader({ nickname, hasDevice: _hasDevice, hasChildProfile: _hasChildProfile }: HomeHeaderProps) {
  const { scale, verticalScale, fontScale } = useResponsive();

  const styles = createResponsiveStyles(
    {
      header: [mt(verticalScale(SIZES.spacing.xl)), mb(verticalScale(SIZES.spacing.lg))],
      welcomeText: [
        fontSize(fontScale(SIZES.fontSize.xlarge)),
        { color: COLORS.text },
        mb(scale(SIZES.spacing.xs)),
      ],
      nicknameText: [{ color: COLORS.primary }],
      subtitleText: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: COLORS.secondary },
        mt(scale(SIZES.spacing.xs)),
      ],
    },
    { scale, verticalScale, fontScale }
  );


  return (
    <View style={styles.header}>
      <Text style={styles.welcomeText} fontWeight="bold">
        안녕하세요, <Text style={styles.nicknameText} fontWeight="bold">{nickname}님</Text>
      </Text>
    </View>
  );
}