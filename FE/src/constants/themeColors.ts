export type ThemePalette = {
    // 배경
    background: string;
    backgroundCard: string;
    /** 우리 아이 프로필 카드 배경 */
    backgroundProfileCard: string;
    backgroundEmpty: string;    
  
    // 텍스트
    text: string;               
    textSecondary: string;       
    textMuted: string;           
  
    // 강조
    primary: string;            
    accentBlue: string;         
  
    // 카드/버튼
    cardBorder: string;
    sectionTitleBar: string;      
  
    // 탐사일지 CTA
    reportCtaGradientStart: string;
    reportCtaGradientEnd: string;
    reportCtaBorder: string;
  
    // 탭바
    tabBarBackground: string;
    tabBarBorder: string;
    tabBarActive: string;
    tabBarInactive: string;
  
    // 기타
    iconDefault: string;          
    tagBg: string;             
    tagBorder: string;
    tagText: string;
  };
  
  // 라이트
export const lightTheme: ThemePalette = {
    background: '#FFFFFF',
    backgroundCard: '#FFFFFF',
    backgroundProfileCard: '#F1F5F9',
    backgroundEmpty: '#FFFFFF',
    text: '#0B1120',
    textSecondary: '#64748b',
    textMuted: '#94a3b8',
    primary: '#FFD646',
    accentBlue: '#1D4ED8',
    cardBorder: 'rgba(11, 17, 32, 0.1)',
    sectionTitleBar: '#FFD646',
    reportCtaGradientStart: '#0B1120',
    reportCtaGradientEnd: '#1E293B',
    reportCtaBorder: '#FFFFFF',
    tabBarBackground: 'rgba(255,255,255,0.9)',
    tabBarBorder: '#f1f5f9',
    tabBarActive: '#0B1120',
    tabBarInactive: '#cbd5e1',                   
    iconDefault: '#cbd5e1',                    
    tagBg: '#FFFFFF',
    tagBorder: 'rgba(11, 17, 32, 0.2)',
    tagText: '#0B1120',
  };
  
  // 다크
  export const darkTheme: ThemePalette = {
    background: '#0B1120',
    backgroundCard: '#1E293B',
    backgroundProfileCard: '#1E293B',
    backgroundEmpty: 'rgba(15, 23, 42, 0.5)',  
    text: '#f1f5f9',
    textSecondary: '#94a3b8',
    textMuted: '#64748b',
    primary: '#FFD646',
    accentBlue: '#1D4ED8',
    cardBorder: 'rgba(255, 214, 70, 0.2)', 
    sectionTitleBar: '#FFD646',
    reportCtaGradientStart: '#1e293b',
    reportCtaGradientEnd: '#0f172a',
    reportCtaBorder: 'rgba(255,255,255,0.1)',
    tabBarBackground: 'rgba(30, 41, 59, 0.8)',
    tabBarBorder: '#1e293b',
    tabBarActive: '#FFD646',
    tabBarInactive: '#475569',
    iconDefault: '#475569',
    tagBg: 'rgba(255, 214, 70, 0.1)',
    tagBorder: 'rgba(255, 214, 70, 0.3)',
    tagText: '#FFD646',
  };

export function getTheme(isDark: boolean): ThemePalette {
  return isDark ? darkTheme : lightTheme;
}