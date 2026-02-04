import { ENV } from '@/config/env';
import type { SSEDeviceStatusPayload } from '@/services/sse';
import { parseSSEData } from '@/services/sse';
import type { DeviceStatus } from '@/store/registrationStore';
import { useRegistrationStore } from '@/store/registrationStore';
import { useEffect } from 'react';
import EventSource from 'react-native-sse';

/**
 * 기기 상태 SSE 스트림 구독.
 * - ENV.SSE_DEVICE_STATUS_URL 이 비어 있거나 accessToken 이 없으면 연결하지 않음.
 * - device_status 이벤트 수신 시 registrationStore.deviceInfo 의 isOnline, isOperating 만 갱신.
 */
export function useDeviceStatusSSE(accessToken: string | null) {
  const setDeviceInfo = useRegistrationStore((s) => s.setDeviceInfo);
  const getDeviceInfo = useRegistrationStore.getState;

  useEffect(() => {
    const url = ENV.SSE_DEVICE_STATUS_URL?.trim();
    if (!url || !accessToken) return;

    const es = new EventSource(url, {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    });

    const handleDeviceStatus: Parameters<EventSource['addEventListener']>[1] = (event) => {
        if (!('data' in event) || typeof event.data !== 'string') return;
        const payload = parseSSEData<SSEDeviceStatusPayload>(event.data);
        if (!payload) return;
        const prev = getDeviceInfo().deviceInfo;
        const next: DeviceStatus = prev
          ? { ...prev, isOnline: payload.isOnline, isOperating: payload.isOperating }
          : { batteryPercent: 0, isOnline: payload.isOnline, isOperating: payload.isOperating };
        setDeviceInfo(next);
      };

    es.addEventListener(
        'device_status' as unknown as Parameters<EventSource['addEventListener']>[0],
        handleDeviceStatus
      );
    es.addEventListener('error', (event) => {
      console.warn('[SSE] device_status error', event);
    });

    return () => {
        es.removeAllEventListeners();
      es.close();
    };
}, [accessToken, setDeviceInfo, getDeviceInfo]);
}