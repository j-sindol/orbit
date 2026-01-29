import { apiRequest } from './client';

export interface UserMeResponse {
  id: number;
  email: string;
  nickname: string;
  name?: string | null;
  birth?: string | null;
  device_id?: number | null;
}

export async function getMe(accessToken: string): Promise<UserMeResponse> {
  return apiRequest<UserMeResponse>('/api/v1/app/users/me', {
    method: 'GET',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });
}
