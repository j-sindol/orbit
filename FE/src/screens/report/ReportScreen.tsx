import { Text } from '@/components/common';
import { COLORS, SIZES } from '@/constants';
import { useResponsive } from '@/hooks/useResponsive';
import { TimelineSection } from '@/screens/home/components/TimeLineSection';
import {
    bgBackground,
    center,
    createResponsiveStyles,
    flex1,
    fontSize,
    mb,
    px,
    py,
} from '@/utils/styles';
import { Ionicons } from '@expo/vector-icons';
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
import React, { useMemo, useState } from 'react';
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

function formatDateKey(date: Date): string {
  return format(date, 'yyyy-MM-dd');
}

function formatDisplayDate(date: Date): string {
  return format(date, 'yyyy년 M월 d일', { locale: ko });
}

/** 해당 날짜 리포트/타임라인 (추후 API 연동) */
interface ReportData {
  report: string;
  timelineEvents: { hour: string; text: string }[];
}

// TODO: 실제 API 연동 시 제거. 시연용 목데이터.
function getMockReports(): Record<string, ReportData> {
  const todayKey = formatDateKey(new Date());
  return {
    [todayKey]: {
      report:
        '오늘 철수는 오르비와 함께 시간을 보내며 즐거워했어요.\n\n특히 곰 세마리 동요를 부르면서 웃는 반응이 많았고, 동물들 얘기를 자주 꺼냈어요.\n\n놀이 중간에는 부모님이 보고싶다고도 말했답니다.\n\n전반적으로 안정적이고 즐거운 하루였어요 🙂',
      timelineEvents: [
        { hour: '4시', text: '철수가 조용해졌어요. 아마도 낮잠을 자나봐요.' },
        { hour: '3시', text: '오르비가 주행모드에서 대기 모드로 전환했어요' },
        { hour: '2시', text: '철수가 크게 웃었어요. 로봇이 다가오는게 재밌다고 했어요.' },
        { hour: '1시', text: '철수가 로봇을 불렀어요.' },
        { hour: '12시', text: '오르비가 철수와 함께 하루를 시작했어요!' },
      ],
    },
  };
}

const MOCK_REPORTS = getMockReports();
const WEEKDAY_LABELS = ['일', '월', '화', '수', '목', '금', '토'] as const;

/** 달력 한 달 치 날짜 배열 (앞쪽 빈 칸 포함) */
function getCalendarDays(month: Date): (Date | null)[] {
  const start = startOfMonth(month);
  const end = endOfMonth(month);
  const dayOfWeek = getDay(start); // 0 = 일요일
  const days = eachDayOfInterval({ start, end });
  const padding: null[] = Array(dayOfWeek).fill(null);
  return [...padding, ...days];
}

export function ReportScreen() {
  const insets = useSafeAreaInsets();
  const topInset =
    insets.top || (Platform.OS === 'android' ? (StatusBar.currentHeight ?? 0) : 0);
  const { scale, verticalScale, fontScale } = useResponsive();

  const [selectedDate, setSelectedDate] = useState<Date>(() => new Date());
  const [calendarVisible, setCalendarVisible] = useState(false);
  const [calendarMonth, setCalendarMonth] = useState<Date>(() => new Date());

  const selectedKey = formatDateKey(selectedDate);
  const reportData = MOCK_REPORTS[selectedKey];
  const calendarDays = useMemo(() => getCalendarDays(calendarMonth), [calendarMonth]);

  const styles = createResponsiveStyles(
    {
      container: [flex1, bgBackground],
      scrollContent: [
        px(scale(SIZES.spacing.lg)),
        { paddingTop: verticalScale(SIZES.spacing.md), paddingBottom: scale(100) },
      ],
      header: [
        { alignItems: 'center' as const, marginBottom: scale(SIZES.spacing.lg) },
      ],
      headerTitle: [
        fontSize(fontScale(SIZES.fontSize.xlarge)),
        { color: COLORS.text, fontWeight: 'bold' as const },
      ],
      datePickerButton: [
        {
          flexDirection: 'row' as const,
          alignItems: 'center' as const,
          justifyContent: 'space-between' as const,
          backgroundColor: COLORS.accent,
          borderRadius: scale(SIZES.borderRadius.lg),
          paddingVertical: scale(SIZES.spacing.md),
          paddingHorizontal: scale(SIZES.spacing.lg),
          marginBottom: scale(SIZES.spacing.xl),
          borderWidth: 1,
          borderColor: COLORS.primary + '30',
        },
      ],
      datePickerText: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: COLORS.text, fontWeight: '600' as const },
      ],
      sectionTitle: [
        fontSize(fontScale(SIZES.fontSize.large)),
        { color: COLORS.text, marginBottom: scale(SIZES.spacing.md) },
      ],
      reportCard: [
        {
          backgroundColor: COLORS.primary,
          borderRadius: scale(SIZES.borderRadius.lg),
          padding: scale(SIZES.spacing.lg),
          marginBottom: scale(SIZES.spacing.xl),
        },
      ],
      reportContent: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: COLORS.background, lineHeight: fontScale(22) },
      ],
      reportEmpty: [
        center,
        py(scale(SIZES.spacing.xl)),
        {
          backgroundColor: COLORS.secondary + '15',
          borderRadius: scale(SIZES.borderRadius.lg),
          marginBottom: scale(SIZES.spacing.xl),
        },
      ],
      reportEmptyText: [
        fontSize(fontScale(SIZES.fontSize.medium)),
        { color: COLORS.secondary, textAlign: 'center' as const },
      ],
      timelineSectionWrapper: [mb(scale(SIZES.spacing.lg))],
      // 달력 모달
      modalOverlay: [
        flex1,
        { justifyContent: 'flex-end' as const, backgroundColor: 'rgba(0,0,0,0.4)' },
      ],
      modalSheet: [
        {
          backgroundColor: COLORS.background,
          borderTopLeftRadius: scale(20),
          borderTopRightRadius: scale(20),
          paddingBottom: insets.bottom + scale(SIZES.spacing.lg),
          maxHeight: '80%',
        },
      ],
      modalHeader: [
        {
          flexDirection: 'row' as const,
          alignItems: 'center' as const,
          justifyContent: 'space-between' as const,
          paddingHorizontal: scale(SIZES.spacing.lg),
          paddingVertical: scale(SIZES.spacing.md),
          borderBottomWidth: 1,
          borderBottomColor: COLORS.secondary + '20',
        },
      ],
      modalTitle: [
        fontSize(fontScale(SIZES.fontSize.large)),
        { color: COLORS.text, fontWeight: 'bold' as const },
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
        { color: COLORS.text, fontWeight: '600' as const },
      ],
      weekdayRow: [
        {
          flexDirection: 'row' as const,
          paddingHorizontal: scale(SIZES.spacing.sm),
          marginBottom: scale(4),
        },
      ],
      weekdayCell: [
        center,
        { flex: 1, paddingVertical: scale(4) },
      ],
      weekdayLabelText: [
        fontSize(fontScale(SIZES.fontSize.small)),
        { color: COLORS.secondary },
      ],
      calendarGrid: [
        {
          flexDirection: 'row' as const,
          flexWrap: 'wrap' as const,
          paddingHorizontal: scale(SIZES.spacing.sm),
        },
      ],
      calendarDayCell: [
        center,
        {
          width: `${100 / 7}%` as const,
          paddingVertical: scale(10),
          paddingHorizontal: scale(4),
        },
      ],
      calendarDayInner: [
        center,
        {
          width: scale(36),
          height: scale(36),
          borderRadius: scale(18),
        },
      ],
      calendarDayInnerSelected: { backgroundColor: COLORS.primary },
      calendarDayInnerToday: {
        borderWidth: 1,
        borderColor: COLORS.primary,
      },
      calendarDayText: [fontSize(fontScale(SIZES.fontSize.small)), { color: COLORS.text }],
      calendarDayTextSelected: { color: COLORS.background },
      calendarDayTextSunday: { color: COLORS.error },
      calendarDayTextSaturday: { color: COLORS.primary },
    },
    { scale, verticalScale, fontScale }
  );

  const todayKey = formatDateKey(new Date());

  const handleSelectDate = (date: Date) => {
    setSelectedDate(date);
    setCalendarVisible(false);
  };

  return (
    <View
      style={[
        styles.container,
        {
          paddingTop: topInset,
          paddingLeft: insets.left,
          paddingRight: insets.right,
        },
      ]}
    >
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.header}>
          <Text style={styles.headerTitle}>탐사 일지 모음집</Text>
        </View>

        {/* 날짜 선택 토글 */}
        <TouchableOpacity
          style={styles.datePickerButton}
          onPress={() => setCalendarVisible(true)}
          activeOpacity={0.7}
        >
          <Text style={styles.datePickerText}>
            {formatDisplayDate(selectedDate)}
          </Text>
          <Ionicons name="calendar-outline" size={scale(22)} color={COLORS.primary} />
        </TouchableOpacity>

        {/* 해당 날짜의 리포트 */}
        <Text style={styles.sectionTitle} fontWeight="bold">
          오늘의 탐사 일지
        </Text>
        {reportData?.report ? (
          <View style={styles.reportCard}>
            <View style={{ flexDirection: 'row', marginBottom: scale(8) }}>
              <Ionicons name="rocket" size={scale(18)} color={COLORS.background} />
            </View>
            <Text style={styles.reportContent}>{reportData.report}</Text>
          </View>
        ) : (
          <View style={styles.reportEmpty}>
            <Text style={styles.reportEmptyText}>
              해당 날짜의 리포트가 없습니다.
            </Text>
          </View>
        )}

        {/* 타임라인 (홈과 동일 UI, 기준 시간 없음) */}
        <View style={styles.timelineSectionWrapper}>
          <TimelineSection
            isFullyRegistered
            events={reportData?.timelineEvents}
            showTimeCaption={false}
          />
        </View>
      </ScrollView>

      {/* 밑에서 올라오는 달력 모달 */}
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
                <Ionicons name="close" size={scale(24)} color={COLORS.text} />
              </TouchableOpacity>
            </View>

            <View style={styles.monthNavRow}>
              <TouchableOpacity
                onPress={() => setCalendarMonth((m) => subMonths(m, 1))}
                hitSlop={{ top: 12, bottom: 12, left: 12, right: 12 }}
              >
                <Ionicons name="chevron-back" size={scale(24)} color={COLORS.primary} />
              </TouchableOpacity>
              <Text style={styles.monthNavText}>
                {format(calendarMonth, 'yyyy년 M월', { locale: ko })}
              </Text>
              <TouchableOpacity
                onPress={() => setCalendarMonth((m) => addMonths(m, 1))}
                hitSlop={{ top: 12, bottom: 12, left: 12, right: 12 }}
              >
                <Ionicons name="chevron-forward" size={scale(24)} color={COLORS.primary} />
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
              {calendarDays.map((day, index) => {
                if (day === null) {
                  return <View key={`empty-${index}`} style={styles.calendarDayCell} />;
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
          </Pressable>
        </Pressable>
      </Modal>
    </View>
  );
}
