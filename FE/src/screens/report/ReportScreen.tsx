import { Text } from '@/components/common';
import { COLORS, FONTS, SIZES } from '@/constants';
import { useTheme } from '@/context/ThemeContext';
import { DEFAULT_TIMELINE_EVENTS, formatDateKey } from '@/data/mockReports';
import { useResponsive } from '@/hooks/useResponsive';
import { SectionTitle } from '@/screens/home/components/SectionTitle';
import { TimelineSection } from '@/screens/home/components/TimeLineSection';
import { reportsApi } from '@/services';
import type { ApiError } from '@/services/api/client';
import { useAuthStore } from '@/store/authStore';
import { useRegistrationStore } from '@/store/registrationStore';
import { parseReportSections } from '@/utils/reportParser';
import {
  cardShadow,
  center,
  createResponsiveStyles,
  flex1,
  fontSize,
  mb,
  px,
  py
} from '@/utils/styles';
import { Ionicons } from '@expo/vector-icons';
import { useNavigation } from '@react-navigation/native';
import {
  addMonths,
  eachDayOfInterval,
  endOfMonth,
  format,
  getDay,
  startOfMonth,
  subMonths,
} from 'date-fns';
import { ko } from 'date-fns/locale';
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ActivityIndicator,
  Animated,
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StatusBar,
  TouchableOpacity,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

function formatDisplayDate(date: Date): string {
  return format(date, 'yyyy년 M월 d일', { locale: ko });
}

const WEEKDAY_LABELS = ['일', '월', '화', '수', '목', '금', '토'] as const;

function getCalendarDays(month: Date): (Date | null)[] {
  const start = startOfMonth(month);
  const end = endOfMonth(month);
  const dayOfWeek = getDay(start);
  const days = eachDayOfInterval({ start, end });
  const padding: null[] = Array(dayOfWeek).fill(null);
  return [...padding, ...days];
}

export function ReportScreen() {
  const insets = useSafeAreaInsets();
  const topInset =
    insets.top || (Platform.OS === 'android' ? (StatusBar.currentHeight ?? 0) : 0);
  const { scale, verticalScale, fontScale } = useResponsive();
  const { deviceRegistered, childProfileRegistered } = useRegistrationStore();
  const isFullyRegistered = deviceRegistered && childProfileRegistered;
  const navigation = useNavigation();
  const { theme } = useTheme();
  const [selectedDate, setSelectedDate] = useState<Date>(() => new Date());
  const rocketAnim = useRef(new Animated.Value(0)).current;
  const star1 = useRef(new Animated.Value(0.3)).current;
  const star2 = useRef(new Animated.Value(0.3)).current;
  const star3 = useRef(new Animated.Value(0.3)).current;
  const [calendarVisible, setCalendarVisible] = useState(false);
  const [calendarMonth, setCalendarMonth] = useState<Date>(() => new Date());
  const [reportSlideIndex, setReportSlideIndex] = useState(0);
  const [reportText, setReportText] = useState<string | null>(null);
  const [reportLoading, setReportLoading] = useState(false);
  const [, setReportNotFound] = useState(false);

  const accessToken = useAuthStore((s) => s.accessToken);
  const selectedKey = formatDateKey(selectedDate);
  const calendarDays = useMemo(() => getCalendarDays(calendarMonth), [calendarMonth]);

  const fetchReport = useCallback(async () => {
    if (!accessToken) {
      setReportText(null);
      setReportLoading(false);
      setReportNotFound(false);
      return;
    }
    setReportLoading(true);
    setReportNotFound(false);
    try {
      const res = await reportsApi.getReport(accessToken, selectedKey);
      setReportText(res.report_text);
    } catch (err) {
      const apiErr = err as ApiError;
      if (apiErr?.status === 404) {
        setReportNotFound(true);
        setReportText(null);
      } else {
        setReportText(null);
      }
    } finally {
      setReportLoading(false);
    }
  }, [accessToken, selectedKey]);

  useEffect(() => {
    fetchReport();
  }, [fetchReport]);

  useEffect(() => {
    setReportSlideIndex(0);
  }, [selectedKey]);

  useEffect(() => {
    const rocketLoop = Animated.loop(
      Animated.sequence([
        Animated.timing(rocketAnim, {
          toValue: 1,
          duration: 2500,
          useNativeDriver: true,
        }),
        Animated.timing(rocketAnim, {
          toValue: 0,
          duration: 2500,
          useNativeDriver: true,
        }),
      ])
    );
    rocketLoop.start();
    return () => rocketLoop.stop();
  }, [rocketAnim]);

  useEffect(() => {
    const twinkle = (anim: Animated.Value, delay: number) =>
      Animated.loop(
        Animated.sequence([
          Animated.delay(delay),
          Animated.timing(anim, {
            toValue: 1,
            duration: 800,
            useNativeDriver: true,
          }),
          Animated.timing(anim, {
            toValue: 0.25,
            duration: 800,
            useNativeDriver: true,
          }),
        ])
      );
    const loop1 = twinkle(star1, 0);
    const loop2 = twinkle(star2, 400);
    const loop3 = twinkle(star3, 800);
    loop1.start();
    loop2.start();
    loop3.start();
    return () => {
      loop1.stop();
      loop2.stop();
      loop3.stop();
    };
  }, [star1, star2, star3]);

  const reportSections = useMemo(
    () => (reportText ? parseReportSections(reportText) : []),
    [reportText]
  );
  const timelineEvents = reportText ? DEFAULT_TIMELINE_EVENTS : undefined;

  const goPrevSlide = () => {
    setReportSlideIndex((i) => Math.max(0, i - 1));
  };
  const goNextSlide = () => {
    setReportSlideIndex((i) => Math.min(reportSections.length - 1, i + 1));
  };

  const styles = createResponsiveStyles(
    {
      container: [flex1, { backgroundColor: theme.background }],
      scrollContent: [
        px(scale(SIZES.spacing.lg)),
        { paddingTop: verticalScale(SIZES.spacing.md), paddingBottom: scale(100) },
      ],
      headerSticky: [
        {
          flexDirection: 'row' as const,
          alignItems: 'center' as const,
          justifyContent: 'space-between' as const,
          marginHorizontal: -scale(SIZES.spacing.lg),
          paddingLeft: 0, paddingRight: scale(16) + scale(SIZES.spacing.lg),
          paddingTop: topInset,
          paddingBottom: scale(16),
          backgroundColor: theme.background + 'E6',
          borderBottomWidth: 1,
          borderBottomColor: theme.cardBorder,
        },
      ],
      headerTitleCenter: [
        fontSize(fontScale(SIZES.fontSize.xlarge)),
        { color: theme.text, fontWeight: 'bold' as const },
      ],
      headerIconButton: [
        {
          width: scale(40),
          height: scale(40),
          borderRadius: scale(20),
          justifyContent: 'center' as const,
          alignItems: 'center' as const,
        },
      ],
      headerTitleWrap: [
        {
          position: 'absolute' as const,
          left: 0,
          right: 0,
          top: topInset,
          height: scale(40),
          justifyContent: 'center' as const,
          alignItems: 'center' as const,
          pointerEvents: 'box-none' as const,
        },
      ],
      heroBlock: [
        {
          marginHorizontal: -scale(SIZES.spacing.lg),
          height: verticalScale(128),
          marginBottom: verticalScale(SIZES.spacing.xl),
          backgroundColor: COLORS.primary,
          overflow: 'hidden' as const,
          justifyContent: 'center' as const,
          alignItems: 'center' as const,
        },
      ],
      heroRocketWrap: {
        flexDirection: 'row' as const,
        alignItems: 'center' as const,
        justifyContent: 'center' as const,
      },
      datePickerButton: [
        {
          flexDirection: 'row' as const,
          alignItems: 'center' as const,
          justifyContent: 'space-between' as const,
          backgroundColor: theme.backgroundCard,
          borderRadius: scale(16),
          paddingVertical: scale(SIZES.spacing.md),
          paddingHorizontal: scale(SIZES.spacing.lg),
          marginBottom: scale(SIZES.spacing.lg),
          borderWidth: 2,
          borderColor: theme.primary,
          shadowColor: theme.primary,
          shadowOffset: { width: 0, height: 0 },
          shadowOpacity: 0.25,
          shadowRadius: 8,
          elevation: 4,
        },
        cardShadow,
      ],
      datePickerText: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: theme.text, fontWeight: '600' as const },
      ],
      imageBlock: [
        {
          width: '100%',
          aspectRatio: 16 / 9,
          backgroundColor: theme.backgroundCard,
          borderRadius: scale(SIZES.borderRadius.lg),
          overflow: 'hidden' as const,
          marginBottom: scale(SIZES.spacing.lg),
          borderWidth: 2,
          borderColor: theme.cardBorder,
        },
        cardShadow,
      ],
      imagePlaceholder: [
        center,
        {
          position: 'absolute' as const,
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
        },
      ],
      imagePlaceholderText: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: theme.textSecondary },
      ],
      reportSliderWrapper: {
        position: 'relative' as const,
        marginBottom: scale(SIZES.spacing.md),
      },
      reportSlideArrow: {
        position: 'absolute' as const,
        top: 0,
        bottom: 0,
        justifyContent: 'center' as const,
        paddingHorizontal: scale(SIZES.spacing.sm),
        zIndex: 10,
        opacity: 0.75,
      },
      reportSlideArrowLeft: {
        left: 0,
      },
      reportSlideArrowRight: {
        right: 0,
      },
      reportSlideArrowDisabled: {
        opacity: 0.3,
      },
      reportSlideContainer: {
        width: '100%' as const,
      },
      reportSlideCard: [
        {
          backgroundColor: theme.backgroundCard,
          borderRadius: scale(20),
          padding: scale(SIZES.spacing.md),
          paddingLeft: scale(44),
          paddingRight: scale(44),
          minHeight: scale(200),
          borderWidth: 3,
          borderColor: theme.cardBorder,
          overflow: 'hidden' as const,
          flexDirection: 'column' as const,
        },
        cardShadow,
      ],
      reportCardLines: {
        position: 'absolute' as const,
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        opacity: 0.08,
      },
      reportCardLine: {
        height: verticalScale(26),
        borderBottomWidth: 1,
        borderBottomColor: theme.textMuted,
      },
      reportCardDecorationIcon: {
        position: 'absolute' as const,
        top: scale(16),
        right: scale(16),
        opacity: 0.12,
        zIndex: 5,
      },
      reportSlideHeader: {
        alignItems: 'center' as const,
        marginBottom: scale(SIZES.spacing.sm),
        zIndex: 10,
      },
      reportSlideTitle: [
        fontSize(fontScale(SIZES.fontSize.xlarge)),
        {
          fontFamily: FONTS.reportHandwriting,
          color: theme.accentBlue,
          fontWeight: 'bold' as const,
          textAlign: 'center' as const,
        },
      ],
      reportSlideUnderline: {
        width: scale(60),
        height: 3,
        backgroundColor: theme.sectionTitleBar,
        borderRadius: 2,
        marginTop: scale(6),
      },
      reportSlideHeaderWrap: {
        alignItems: 'center' as const,
        marginBottom: scale(SIZES.spacing.sm),
        zIndex: 10,
      },
      reportSlideContentScroll: {
        zIndex: 10,
        flex: 1,
      },
      reportSlideContentInner: {
        paddingTop: scale(SIZES.spacing.md),
        paddingBottom: scale(SIZES.spacing.sm),
      },
      reportLineContainer: {
        flexDirection: 'row' as const,
        alignItems: 'flex-start' as const,
        marginBottom: scale(6),
      },
      reportBullet: [
        fontSize(fontScale(SIZES.fontSize.xlarge)),
        {
          fontFamily: FONTS.reportHandwriting,
          color: theme.primary,
          marginRight: scale(6),
          lineHeight: fontScale(SIZES.fontSize.large) * 1.4,
        },
      ],
      reportContent: [
        fontSize(fontScale(SIZES.fontSize.xlarge)),
        {
          fontFamily: FONTS.reportHandwriting,
          color: theme.text,
          lineHeight: fontScale(SIZES.fontSize.large) * 1.4,
          flex: 1,
        },
      ],
      reportPagination: {
        flexDirection: 'row' as const,
        justifyContent: 'center' as const,
        alignItems: 'center' as const,
        gap: scale(8),
        marginTop: 'auto' as const,
        paddingTop: scale(SIZES.spacing.sm),
        zIndex: 10,
      },
      reportDot: {
        width: scale(10),
        height: scale(10),
        borderRadius: scale(5),
        backgroundColor: theme.sectionTitleBar,
      },
      reportDotActive: {
        backgroundColor: theme.primary,
        width: scale(28),
      },
      reportEmpty: [
        {
          backgroundColor: theme.backgroundCard,
          borderRadius: scale(20),
          marginBottom: scale(SIZES.spacing.xl),
          borderWidth: 3,
          borderColor: theme.cardBorder,
          minHeight: scale(200),
          overflow: 'hidden' as const,
          padding: scale(SIZES.spacing.md),
          paddingLeft: scale(44),
          paddingRight: scale(44),
        },
        cardShadow,
      ],
      reportEmptyInner: [
        center,
        py(scale(SIZES.spacing.xl)),
        { zIndex: 10 },
      ],
      reportEmptyIcon: {
        marginBottom: scale(SIZES.spacing.sm),
      },
      reportEmptyText: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        {
          fontFamily: FONTS.reportHandwriting,
          color: theme.textSecondary,
          textAlign: 'center' as const,
        },
      ],
      timelineSectionWrapper: [
        mb(scale(SIZES.spacing.lg)),
        { marginTop: verticalScale(SIZES.spacing.xl) },
      ],
      modalOverlay: [
        flex1,
        { justifyContent: 'flex-end' as const, backgroundColor: 'rgba(0,0,0,0.45)' },
      ],
      modalSheet: [
        {
          backgroundColor: theme.backgroundCard,
          borderTopLeftRadius: scale(20),
          borderTopRightRadius: scale(20),
          paddingBottom: insets.bottom + scale(SIZES.spacing.lg),
          maxHeight: '80%',
          borderTopWidth: 2,
          borderLeftWidth: 2,
          borderRightWidth: 2,
          borderColor: theme.primary,
        },
        cardShadow,
      ],
      modalHeader: [
        {
          flexDirection: 'row' as const,
          alignItems: 'center' as const,
          justifyContent: 'space-between' as const,
          paddingHorizontal: scale(SIZES.spacing.lg),
          paddingVertical: scale(SIZES.spacing.md),
          borderBottomWidth: 2,
          borderBottomColor: theme.primary + '40',
        },
      ],
      modalTitle: [
        fontSize(fontScale(SIZES.fontSize.large)),
        { color: theme.text, fontWeight: 'bold' as const },
      ],
      monthNavRow: [
        {
          flexDirection: 'row' as const,
          alignItems: 'center' as const,
          justifyContent: 'space-between' as const,
          paddingHorizontal: scale(SIZES.spacing.lg),
          paddingVertical: scale(SIZES.spacing.sm),
        },
      ],
      monthNavText: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: theme.text, fontWeight: '600' as const },
      ],
      weekdayRow: [
        {
          flexDirection: 'row' as const,
          paddingHorizontal: scale(SIZES.spacing.lg),
          marginBottom: scale(6),
        },
      ],
      weekdayCell: [
        center,
        { flex: 1, minWidth: 0, paddingVertical: scale(4) },
      ],
      weekdayLabelText: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: theme.textSecondary },
      ],
      calendarGrid: [
        {
          paddingHorizontal: scale(SIZES.spacing.lg),
        },
      ],
      calendarRow: [
        {
          flexDirection: 'row' as const,
          marginBottom: scale(2),
        },
      ],
      calendarDayCell: [
        center,
        {
          flex: 1,
          minWidth: 0,
          paddingVertical: scale(8),
        },
      ],
      calendarDayInner: [
        center,
        {
          width: scale(36),
          height: scale(36),
          borderRadius: scale(18),
          backgroundColor: theme.backgroundCard,
          borderWidth: 2,
          borderColor: theme.primary,
        },
        cardShadow,
      ],
      calendarDayInnerSelected: {
        backgroundColor: COLORS.primary,
        borderColor: COLORS.primary,
      },
      calendarDayInnerToday: {
        borderWidth: 2,
        borderColor: theme.primary,
      },
      calendarDayText: [fontSize(fontScale(SIZES.fontSize.small)), { color: theme.text }],
      calendarDayTextSelected: { color: '#FFFFFF' },
      calendarDayTextSunday: { color: COLORS.error },
      calendarDayTextSaturday: { color: theme.accentBlue },
    },
    { scale, verticalScale, fontScale }
  );

  const todayKey = formatDateKey(new Date());

  const handleSelectDate = (date: Date) => {
    setSelectedDate(date);
    setCalendarVisible(false);
  };

  const isNextMonthDisabled =
    format(calendarMonth, 'yyyy-MM') >= format(new Date(), 'yyyy-MM');

  const rocketTranslateY = rocketAnim.interpolate({
    inputRange: [0, 1],
    outputRange: [0, -12],
  });
  const rocketTranslateX = rocketAnim.interpolate({
    inputRange: [0, 1],
    outputRange: [0, 8],
  });

  return (
    <View
      style={[
        styles.container,
        { paddingLeft: insets.left, paddingRight: insets.right },
      ]}
    >
      <ScrollView
        style={{ flex: 1 }}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.headerSticky}>
          <TouchableOpacity
            style={styles.headerIconButton}
            onPress={() => navigation.goBack()}
            activeOpacity={0.7}
          >
            <Ionicons name="chevron-back" size={scale(24)} color={theme.primary} />
          </TouchableOpacity>
          <View style={styles.headerTitleWrap}>
            <Text style={styles.headerTitleCenter}>탐사 일지 모음집</Text>
          </View>
          <View style={styles.headerIconButton} />
        </View>

        <View style={styles.heroBlock}>
          <Animated.View
            style={[
              {
                position: 'absolute',
                top: verticalScale(16),
                left: scale(40),
                width: 4,
                height: 4,
                borderRadius: 2,
                backgroundColor: '#fff',
              },
              { opacity: star1 },
            ]}
          />
          <Animated.View
            style={[
              {
                position: 'absolute',
                top: verticalScale(40),
                left: '25%',
                width: 2,
                height: 2,
                borderRadius: 1,
                backgroundColor: theme.primary,
              },
              { opacity: star2 },
            ]}
          />
          <Animated.View
            style={[
              {
                position: 'absolute',
                top: verticalScale(80),
                left: '50%',
                marginLeft: -2,
                width: 4,
                height: 4,
                borderRadius: 2,
                backgroundColor: '#fff',
              },
              { opacity: star3 },
            ]}
          />
          <Animated.View
            style={[
              styles.heroRocketWrap,
              {
                transform: [
                  { rotate: '45deg' },
                  { translateY: rocketTranslateY },
                  { translateX: rocketTranslateX },
                ],
              },
            ]}
          >
            <Ionicons
              name="rocket"
              size={scale(36)}
              color={theme.primary}
            />
          </Animated.View>
        </View>

        <TouchableOpacity
          style={styles.datePickerButton}
          onPress={() => setCalendarVisible(true)}
          activeOpacity={0.7}
        >
          <Text style={styles.datePickerText}>
            {formatDisplayDate(selectedDate)}
          </Text>
          <Ionicons name="calendar-outline" size={scale(22)} color={theme.primary} />
        </TouchableOpacity>

        <SectionTitle
          title={`${format(selectedDate, 'M월 d일', { locale: ko })}의 탐사일지`}
        />

        {isFullyRegistered && (
          <View style={styles.imageBlock}>
            <View style={styles.imagePlaceholder}>
              <Ionicons name="image-outline" size={scale(36)} color={theme.textSecondary} />
              <Text style={[styles.imagePlaceholderText, { marginTop: scale(6) }]}>
                대표 이미지
              </Text>
            </View>
          </View>
        )}

        
        {reportLoading ? (
          <View style={styles.reportEmpty}>
            <View style={styles.reportCardLines}>
              {[...Array(12)].map((_, i) => (
                <View key={i} style={styles.reportCardLine} />
              ))}
            </View>
            <View style={styles.reportCardDecorationIcon}>
              <Ionicons name="planet-outline" size={scale(28)} color={theme.accentBlue} />
            </View>
            <View style={styles.reportEmptyInner}>
              <ActivityIndicator size="large" color={theme.primary} style={styles.reportEmptyIcon} />
              <Text style={styles.reportEmptyText}>불러오는 중...</Text>
            </View>
          </View>
        ) : reportText ? (
          reportSections.length > 0 ? (
            <View style={styles.reportSliderWrapper}>
              <View style={styles.reportSlideContainer}>
                {(() => {
                  const section = reportSections[reportSlideIndex];
                  if (!section) return null;
                  return (
                    <View style={styles.reportSlideCard}>
                      <View style={styles.reportCardLines}>
                        {[...Array(12)].map((_, i) => (
                          <View key={i} style={styles.reportCardLine} />
                        ))}
                      </View>
                      <View style={styles.reportCardDecorationIcon}>
                        <Ionicons name="planet-outline" size={scale(28)} color={theme.accentBlue} />
                      </View>
                      <View style={styles.reportSlideHeaderWrap}>
                        <View style={styles.reportSlideHeader}>
                          <Text style={styles.reportSlideTitle}>{section.title}</Text>
                        </View>
                        <View style={styles.reportSlideUnderline} />
                      </View>
                      <View style={styles.reportSlideContentScroll}>
                        <View style={styles.reportSlideContentInner}>
                          {section.content
                            .trim()
                            .split(/\n/)
                            .filter(Boolean)
                            .map((line, i) => {
                              const isBullet = line.trim().startsWith('- ');
                              const text = isBullet ? line.trim().slice(2) : line.trim();
                              return (
                                <View key={i} style={styles.reportLineContainer}>
                                  {isBullet && (
                                    <Text style={styles.reportBullet}>•</Text>
                                  )}
                                  <Text style={styles.reportContent}>{text}</Text>
                                </View>
                              );
                            })}
                        </View>
                      </View>
                      <View style={styles.reportPagination}>
                        {reportSections.map((_, idx) => (
                          <TouchableOpacity
                            key={idx}
                            onPress={() => setReportSlideIndex(idx)}
                            style={[
                              styles.reportDot,
                              idx === reportSlideIndex && styles.reportDotActive,
                            ]}
                          />
                        ))}
                      </View>
                    </View>
                  );
                })()}
              </View>

              <TouchableOpacity
                style={[
                  styles.reportSlideArrow,
                  styles.reportSlideArrowLeft,
                  reportSlideIndex === 0 && styles.reportSlideArrowDisabled,
                ]}
                onPress={goPrevSlide}
                disabled={reportSlideIndex === 0}
                activeOpacity={0.7}
              >
                <Ionicons
                  name="chevron-back"
                  size={scale(22)}
                  color={reportSlideIndex === 0 ? theme.textSecondary + '99' : theme.primary + '99'}
                />
              </TouchableOpacity>

              <TouchableOpacity
                style={[
                  styles.reportSlideArrow,
                  styles.reportSlideArrowRight,
                  reportSlideIndex >= reportSections.length - 1 && styles.reportSlideArrowDisabled,
                ]}
                onPress={goNextSlide}
                disabled={reportSlideIndex >= reportSections.length - 1}
                activeOpacity={0.7}
              >
                <Ionicons
                  name="chevron-forward"
                  size={scale(22)}
                  color={
                    reportSlideIndex >= reportSections.length - 1
                      ? theme.textSecondary + '99'
                      : theme.primary + '99'
                  }
                />
              </TouchableOpacity>
            </View>
          ) : (
            <View style={styles.reportEmpty}>
              <View style={styles.reportCardLines}>
                {[...Array(12)].map((_, i) => (
                  <View key={i} style={styles.reportCardLine} />
                ))}
              </View>
              <View style={styles.reportCardDecorationIcon}>
                <Ionicons name="document-text-outline" size={scale(28)} color={theme.textMuted} />
              </View>
              <View style={styles.reportEmptyInner}>
                <Ionicons name="document-text-outline" size={scale(48)} color={theme.textMuted} style={styles.reportEmptyIcon} />
                <Text style={styles.reportEmptyText}>
                  리포트 형식이 올바르지 않습니다.
                </Text>
              </View>
            </View>
          )
        ) : (
          <View style={styles.reportEmpty}>
            <View style={styles.reportCardLines}>
              {[...Array(12)].map((_, i) => (
                <View key={i} style={styles.reportCardLine} />
              ))}
            </View>
            <View style={styles.reportCardDecorationIcon}>
              <Ionicons name="document-text-outline" size={scale(28)} color={theme.textMuted} />
            </View>
            <View style={styles.reportEmptyInner}>
              <Ionicons name="document-text-outline" size={scale(48)} color={theme.textMuted} style={styles.reportEmptyIcon} />
              <Text style={styles.reportEmptyText}>
                해당 날짜의 리포트가 없습니다.
              </Text>
            </View>
          </View>
        )}

        <View style={styles.timelineSectionWrapper}>
          <TimelineSection
            isFullyRegistered={isFullyRegistered}
            events={timelineEvents}
            showTimeCaption={false}
          />
        </View>
      </ScrollView>

      <Modal
        visible={calendarVisible}
        transparent
        animationType="slide"
        onRequestClose={() => setCalendarVisible(false)}
      >
        <Pressable
          style={styles.modalOverlay}
          onPress={() => setCalendarVisible(false)}
        >
          <Pressable style={styles.modalSheet} onPress={(e) => e.stopPropagation()}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>날짜 선택</Text>
              <TouchableOpacity
                onPress={() => setCalendarVisible(false)}
                hitSlop={{ top: 12, bottom: 12, left: 12, right: 12 }}
              >
                <Ionicons name="close" size={scale(24)} color={theme.text} />
              </TouchableOpacity>
            </View>

            <View style={styles.monthNavRow}>
              <TouchableOpacity
                onPress={() => setCalendarMonth((m) => subMonths(m, 1))}
                hitSlop={{ top: 12, bottom: 12, left: 12, right: 12 }}
              >
                <Ionicons name="chevron-back" size={scale(24)} color={theme.primary} />
              </TouchableOpacity>
              <Text style={styles.monthNavText}>
                {format(calendarMonth, 'yyyy년 M월', { locale: ko })}
              </Text>
              <TouchableOpacity
                onPress={() => setCalendarMonth((m) => addMonths(m, 1))}
                hitSlop={{ top: 12, bottom: 12, left: 12, right: 12 }}
                disabled={isNextMonthDisabled}
                style={{ opacity: isNextMonthDisabled ? 0.4 : 1 }}
              >
                <Ionicons
                  name="chevron-forward"
                  size={scale(24)}
                  color={theme.primary}
                />
              </TouchableOpacity>
            </View>

            <View style={styles.weekdayRow}>
              {WEEKDAY_LABELS.map((label) => (
                <View key={label} style={styles.weekdayCell}>
                  <Text style={styles.weekdayLabelText}>{label}</Text>
                </View>
              ))}
            </View>

            <View style={styles.calendarGrid}>
              {(() => {
                const rows: (Date | null)[][] = [];
                for (let i = 0; i < calendarDays.length; i += 7) {
                  const row = calendarDays.slice(i, i + 7);
                  rows.push(
                    row.length < 7 ? [...row, ...Array(7 - row.length).fill(null)] : row
                  );
                }
                return rows.map((row, rowIndex) => (
                  <View key={`row-${rowIndex}`} style={styles.calendarRow}>
                    {row.map((day, colIndex) => {
                      if (day === null) {
                        return (
                          <View key={`empty-${rowIndex}-${colIndex}`} style={styles.calendarDayCell} />
                        );
                      }
                      const key = formatDateKey(day);
                      const isSelected = key === selectedKey;
                      const isToday = key === todayKey;
                      const dayOfWeek = getDay(day);
                      const isSunday = dayOfWeek === 0;
                      const isSaturday = dayOfWeek === 6;
                      return (
                        <View key={key} style={styles.calendarDayCell}>
                          <TouchableOpacity
                            style={[
                              styles.calendarDayInner,
                              isSelected && styles.calendarDayInnerSelected,
                              !isSelected && isToday && styles.calendarDayInnerToday,
                            ]}
                            onPress={() => handleSelectDate(day)}
                            activeOpacity={0.7}
                          >
                            <Text
                              style={[
                                styles.calendarDayText,
                                isSelected && styles.calendarDayTextSelected,
                                !isSelected && isSunday && styles.calendarDayTextSunday,
                                !isSelected && isSaturday && styles.calendarDayTextSaturday,
                              ]}
                            >
                              {format(day, 'd')}
                            </Text>
                          </TouchableOpacity>
                        </View>
                      );
                    })}
                  </View>
                ));
              })()}
            </View>
          </Pressable>
        </Pressable>
      </Modal>
    </View>
  );
}