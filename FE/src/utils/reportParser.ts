/**
 * 탐사 일지 본문을 [섹션명] 기준으로 파싱합니다.
 * 예: "[오늘의 한 줄 요약]\n내용..." → [{ title: '오늘의 한 줄 요약', content: '내용...' }]
 */
export interface ParsedReportSection {
  title: string;
  content: string;
}

export function parseReportSections(reportText: string): ParsedReportSection[] {
  if (!reportText?.trim()) return [];

  const parts = reportText.trim().split(/\s*\[([^\]]+)\]\s*/).filter(Boolean);
  const sections: ParsedReportSection[] = [];

  for (let i = 0; i < parts.length; i += 2) {
    const title = parts[i]?.trim() ?? '';
    const content = (i + 1 < parts.length ? parts[i + 1] : '').trim();
    if (title) sections.push({ title, content });
  }

  return sections;
}
