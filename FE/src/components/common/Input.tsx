import { Text } from '@/components/common';
import { COLORS, SIZES } from '@/constants';
import { useResponsive } from '@/hooks/useResponsive';
import {
  bgBackground,
  borderError,
  borderSecondary,
  borderWidth,
  borderRadius,
  fontSize,
  fontWeight,
  h,
  mb,
  mt,
  px,
  textError,
  textPrimary,
} from '@/utils/styles';
import { createResponsiveStyles } from '@/utils/styles';
import React from 'react';
import { TextInput, TextInputProps, View } from 'react-native';

interface InputProps extends TextInputProps {
  label?: string;
  error?: string;
}

export function Input({ label, error, style, ...props }: InputProps) {
  const { scale, verticalScale, fontScale } = useResponsive();

  const styles = createResponsiveStyles(
    {
      container: [mb(scale(SIZES.spacing.md))],
      label: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        fontWeight['600'],
        textPrimary,
        mb(scale(SIZES.spacing.sm)),
      ],
      input: [
        h(scale(SIZES.buttonHeight - 2)),
        borderWidth(scale(1)),
        borderSecondary,
        borderRadius(scale(SIZES.borderRadius.md)),
        px(scale(SIZES.spacing.md)),
        fontSize(fontScale(SIZES.fontSize.large)),
        textPrimary,
        bgBackground,
      ],
      inputError: [borderError],
      errorText: [
        fontSize(fontScale(SIZES.fontSize.small)),
        textError,
        mt(scale(SIZES.spacing.xs)),
      ],
    },
    { scale, verticalScale, fontScale }
  );

  return (
    <View style={styles.container}>
      {label && <Text style={styles.label} fontWeight="medium">{label}</Text>}
      <TextInput
        style={[styles.input, error && styles.inputError, style]}
        placeholderTextColor={COLORS.secondary}
        {...props}
      />
      {error && <Text style={styles.errorText} fontWeight="regular">{error}</Text>}
    </View>
  );
}
