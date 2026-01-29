import { Text } from '@/components/common';
import { COLORS, SIZES } from '@/constants';
import { useResponsive } from '@/hooks/useResponsive';
import {
    center,
    createResponsiveStyles,
    flex1,
    flexRow,
    fontSize,
    mb,
} from '@/utils/styles';
import { Ionicons } from '@expo/vector-icons';
import React from 'react';
import { Image, View } from 'react-native';

interface ChildProfile {
  childId: string;
  name: string;
  ageInMonths: number;
  profileImage?: string;
  notes?: string[];
}

interface ChildProfileCardProps {
  profile: ChildProfile;
}

export function ChildProfileCard({ profile }: ChildProfileCardProps) {
  const { scale, verticalScale, fontScale } = useResponsive();

  const styles = createResponsiveStyles(
    {
      container: [mb(verticalScale(SIZES.spacing.xl))],
      sectionTitle: [
        fontSize(fontScale(SIZES.fontSize.large)),
        { color: COLORS.primary },
        mb(scale(SIZES.spacing.md)),
      ],
      card: [
        {
          backgroundColor: COLORS.background,
          borderWidth: 2,
          borderColor: COLORS.primary,
          borderRadius: scale(SIZES.borderRadius.lg),
          padding: scale(SIZES.spacing.lg),
        },
      ],
      cardContent: [flexRow, { gap: scale(SIZES.spacing.md) }],
      profileImage: [
        {
          width: scale(80),
          height: scale(80),
          borderRadius: scale(40),
          backgroundColor: COLORS.secondary + '30',
        },
      ],
      profileInfo: [flex1],
      childName: [
        fontSize(fontScale(SIZES.fontSize.large)),
        { color: COLORS.text },
        mb(scale(SIZES.spacing.sm)),
      ],
      notesContainer: [
        flexRow,
        {
          flexWrap: 'wrap' as const,
          gap: scale(SIZES.spacing.xs),
        },
      ],
      noteChip: [
        {
          backgroundColor: COLORS.accent,
          borderRadius: scale(SIZES.borderRadius.md),
          paddingHorizontal: scale(12),
          paddingVertical: scale(6),
        },
      ],
      noteText: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: COLORS.primary },
      ],
    },
    { scale, verticalScale, fontScale }
  );

  return (
    <View style={styles.container}>
      <Text style={styles.sectionTitle} fontWeight="bold">우리 아이 프로필</Text>
      <View style={styles.card}>
        <View style={styles.cardContent}>
          {profile.profileImage ? (
            <Image source={{ uri: profile.profileImage }} style={styles.profileImage} />
          ) : (
            <View style={[styles.profileImage, center]}>
              <Ionicons name="person" size={scale(40)} color={COLORS.secondary} />
            </View>
          )}
          <View style={styles.profileInfo}>
            <Text style={styles.childName} fontWeight="bold">
              {profile.name}({profile.ageInMonths}개월) 🔄
            </Text>
            {profile.notes && profile.notes.length > 0 && (
              <View style={styles.notesContainer}>
                {profile.notes.map((note, index) => (
                  <View key={index} style={styles.noteChip}>
                    <Text style={styles.noteText} fontWeight="medium">{note}</Text>
                  </View>
                ))}
              </View>
            )}
          </View>
        </View>
      </View>
    </View>
  );
}