// Environment configuration
export const ENV = {
  API_BASE_URL: process.env.EXPO_PUBLIC_API_BASE_URL || '',
  SSE_DEVICE_STATUS_URL: process.env.EXPO_PUBLIC_SSE_DEVICE_STATUS_URL || '',
} as const;
