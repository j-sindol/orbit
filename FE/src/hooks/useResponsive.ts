import { useMemo } from 'react';
import { useWindowDimensions } from 'react-native';

const BASE_WIDTH = 375;
const BASE_HEIGHT = 812;

export function useResponsive() {
  const dimensions = useWindowDimensions();
  
  const width = dimensions.width || BASE_WIDTH;
  const height = dimensions.height || BASE_HEIGHT;

  return useMemo(() => {
    const scaleRatio = width / BASE_WIDTH;
    const verticalScaleRatio = height / BASE_HEIGHT;
    
    const scale = (size: number): number => size * scaleRatio;
    
    const verticalScale = (size: number): number => size * verticalScaleRatio;
    
    const fontScale = (size: number): number => {
      const scaledSize = size * scaleRatio;
      return Math.max(size * 0.8, Math.min(scaledSize, size * 1.2));
    };

    return {
      scale,
      verticalScale,
      fontScale,
      width,
      height,
      spacing: {
        xs: scale(4),
        sm: scale(8),
        md: scale(16),
        lg: scale(24),
        xl: scale(32),
      },
      borderRadius: {
        sm: scale(4),
        md: scale(8),
        lg: scale(12),
        xl: scale(16),
      },
      fontSize: {
        small: fontScale(12),
        medium: fontScale(14),
        large: fontScale(16),
        xlarge: fontScale(20),
      },
      buttonHeight: scale(50),
    };
  }, [width, height]);
}