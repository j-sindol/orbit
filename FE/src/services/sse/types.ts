// SSE로 받는 기기 상태
export interface SSEDeviceStatusPayload {
    isOnline: boolean;
    isOperating: boolean;
}

// SSE로 받는 타임라인
export interface SSETimelinePayload {
    hour: string;
    text: string;
}

// SSE 이벤트 이름
export interface SSEEventMap {
    device_status: SSEDeviceStatusPayload;
    timeline: SSETimelinePayload;
}

export type SSEEventType = keyof SSEEventMap;