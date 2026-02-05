export interface SSEDeviceStatusPayload {
  isOnline: boolean;
  isOperating: boolean;
}

export interface SSETimelineImagePayload {
  id: number;
  created_at: string;
  short_result_text: string;
}

export interface SSEEventMap {
  device_status: SSEDeviceStatusPayload;
  TIMELINE_IMAGE: SSETimelineImagePayload;
}

export type SSEEventType = keyof SSEEventMap;
