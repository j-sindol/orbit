import { Dimensions } from 'react-native';

const BASE_WIDTH = 375;
const BASE_HEIGHT = 812;


// Dimensions를 함수 내부에서 읽어서 초기 렌더링 시점의 정확한 값을 사용
export const scale = (size: number): number => {
  const { width: SCREEN_WIDTH } = Dimensions.get('window');
  return (SCREEN_WIDTH / BASE_WIDTH) * size;
};

export const verticalScale = (size: number): number => {
  const { height: SCREEN_HEIGHT } = Dimensions.get('window');
  return (SCREEN_HEIGHT / BASE_HEIGHT) * size;
};


export const fontScale = (size: number): number => {
  const { width: SCREEN_WIDTH } = Dimensions.get('window');
  const scaleFactor = SCREEN_WIDTH / BASE_WIDTH;
  const newSize = size * scaleFactor;
  return Math.max(12, Math.min(newSize, size * 1.2));
};