import { ASYNC_STORAGE_KEYS } from '@/constants/keys';
import { authApi, usersApi } from '@/services';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { create } from 'zustand';

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  tokenType: string | null;
  expiresIn: number | null;
  nickname: string | null;
  tokenIssuedAt: number | null;
  hasHydrated: boolean;
  isAuthenticated: boolean;
  hydrate: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    password: string;
    nickname: string;
    name?: string | null;
    birth?: string | null;
  }) => Promise<void>;
  refreshTokens: () => Promise<boolean>;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  refreshToken: null,
  tokenType: null,
  expiresIn: null,
  nickname: null,
  tokenIssuedAt: null,
  hasHydrated: false,
  isAuthenticated: false,
  hydrate: async () => {
    try {
      const [accessToken, refreshToken, tokenType, expiresInStr, nickname, issuedAtStr] = await Promise.all([
        AsyncStorage.getItem(ASYNC_STORAGE_KEYS.ACCESS_TOKEN),
        AsyncStorage.getItem(ASYNC_STORAGE_KEYS.REFRESH_TOKEN),
        AsyncStorage.getItem(ASYNC_STORAGE_KEYS.TOKEN_TYPE),
        AsyncStorage.getItem(ASYNC_STORAGE_KEYS.EXPIRES_IN),
        AsyncStorage.getItem(ASYNC_STORAGE_KEYS.NICKNAME),
        AsyncStorage.getItem(ASYNC_STORAGE_KEYS.TOKEN_ISSUED_AT),
      ]);
      const expiresIn = expiresInStr ? Number(expiresInStr) : null;
      const tokenIssuedAt = issuedAtStr ? Number(issuedAtStr) : null;
      const isExpired =
        expiresIn != null &&
        tokenIssuedAt != null &&
        Date.now() >= tokenIssuedAt + expiresIn * 1000;
      if (isExpired && refreshToken) {
        try {
          const refreshed = await authApi.refresh({ refresh_token: refreshToken });
          const newIssuedAt = Date.now();
          await Promise.all([
            AsyncStorage.setItem(ASYNC_STORAGE_KEYS.ACCESS_TOKEN, refreshed.access_token),
            AsyncStorage.setItem(ASYNC_STORAGE_KEYS.REFRESH_TOKEN, refreshed.refresh_token),
            AsyncStorage.setItem(ASYNC_STORAGE_KEYS.TOKEN_TYPE, refreshed.token_type),
            AsyncStorage.setItem(ASYNC_STORAGE_KEYS.EXPIRES_IN, String(refreshed.expires_in)),
            AsyncStorage.setItem(ASYNC_STORAGE_KEYS.TOKEN_ISSUED_AT, String(newIssuedAt)),
          ]);
          set({
            accessToken: refreshed.access_token,
            refreshToken: refreshed.refresh_token,
            tokenType: refreshed.token_type,
            expiresIn: refreshed.expires_in,
            tokenIssuedAt: newIssuedAt,
            nickname,
            isAuthenticated: true,
            hasHydrated: true,
          });
          return;
        } catch (error) {
          console.warn('Failed to refresh token during hydrate:', error);
        }
      }
      if (isExpired) {
        await Promise.all([
          AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.ACCESS_TOKEN),
          AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.REFRESH_TOKEN),
          AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.TOKEN_TYPE),
          AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.EXPIRES_IN),
          AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.TOKEN_ISSUED_AT),
          AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.NICKNAME),
        ]);
      }
      set({
        accessToken: isExpired ? null : accessToken,
        refreshToken: isExpired ? null : refreshToken,
        tokenType: isExpired ? null : tokenType,
        expiresIn: isExpired ? null : expiresIn,
        nickname: isExpired ? null : nickname,
        tokenIssuedAt: isExpired ? null : tokenIssuedAt,
        isAuthenticated: Boolean(accessToken) && !isExpired,
        hasHydrated: true,
      });
    } catch (error) {
      console.error('Failed to hydrate auth state:', error);
      set({ hasHydrated: true });
    }
  },
  login: async (email, password) => {
    try {
      const result = await authApi.login({ email, password });
      const hasValidTokens =
        typeof result?.access_token === 'string' &&
        result.access_token.length > 0 &&
        typeof result?.refresh_token === 'string' &&
        result.refresh_token.length > 0 &&
        typeof result?.token_type === 'string' &&
        result.token_type.length > 0 &&
        typeof result?.expires_in === 'number' &&
        Number.isFinite(result.expires_in) &&
        result.expires_in > 0;

      if (!hasValidTokens) {
        throw new Error('INVALID_AUTH_RESPONSE');
      }

      const issuedAt = Date.now();
      await Promise.all([
        AsyncStorage.setItem(ASYNC_STORAGE_KEYS.ACCESS_TOKEN, result.access_token),
        AsyncStorage.setItem(ASYNC_STORAGE_KEYS.REFRESH_TOKEN, result.refresh_token),
        AsyncStorage.setItem(ASYNC_STORAGE_KEYS.TOKEN_TYPE, result.token_type),
        AsyncStorage.setItem(ASYNC_STORAGE_KEYS.EXPIRES_IN, String(result.expires_in)),
        AsyncStorage.setItem(ASYNC_STORAGE_KEYS.TOKEN_ISSUED_AT, String(issuedAt)),
      ]);
      set({
        accessToken: result.access_token,
        refreshToken: result.refresh_token,
        tokenType: result.token_type,
        expiresIn: result.expires_in,
        tokenIssuedAt: issuedAt,
        isAuthenticated: true,
      });
      try {
        const profile = await usersApi.getMe(result.access_token);
        await AsyncStorage.setItem(ASYNC_STORAGE_KEYS.NICKNAME, profile.nickname);
        set({ nickname: profile.nickname });
      } catch (error) {
        console.warn('Failed to load profile after login:', error);
      }
    } catch (error) {
      await Promise.all([
        AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.ACCESS_TOKEN),
        AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.REFRESH_TOKEN),
        AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.TOKEN_TYPE),
        AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.EXPIRES_IN),
        AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.TOKEN_ISSUED_AT),
        AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.NICKNAME),
      ]);
      set({
        accessToken: null,
        refreshToken: null,
        tokenType: null,
        expiresIn: null,
        nickname: null,
        tokenIssuedAt: null,
        isAuthenticated: false,
      });
      throw error;
    }
  },
  register: async (payload) => {
    const result = await authApi.register(payload);
    const issuedAt = Date.now();
    await Promise.all([
      AsyncStorage.setItem(ASYNC_STORAGE_KEYS.ACCESS_TOKEN, result.access_token),
      AsyncStorage.setItem(ASYNC_STORAGE_KEYS.REFRESH_TOKEN, result.refresh_token),
      AsyncStorage.setItem(ASYNC_STORAGE_KEYS.TOKEN_TYPE, result.token_type),
      AsyncStorage.setItem(ASYNC_STORAGE_KEYS.EXPIRES_IN, String(result.expires_in)),
      AsyncStorage.setItem(ASYNC_STORAGE_KEYS.TOKEN_ISSUED_AT, String(issuedAt)),
    ]);
    set({
      accessToken: result.access_token,
      refreshToken: result.refresh_token,
      tokenType: result.token_type,
      expiresIn: result.expires_in,
      tokenIssuedAt: issuedAt,
      isAuthenticated: true,
    });
    try {
      const profile = await usersApi.getMe(result.access_token);
      await AsyncStorage.setItem(ASYNC_STORAGE_KEYS.NICKNAME, profile.nickname);
      set({ nickname: profile.nickname });
    } catch (error) {
      console.warn('Failed to load profile after register:', error);
    }
  },
  refreshTokens: async () => {
    try {
      const refreshToken = await AsyncStorage.getItem(ASYNC_STORAGE_KEYS.REFRESH_TOKEN);
      if (!refreshToken) return false;
      const refreshed = await authApi.refresh({ refresh_token: refreshToken });
      const newIssuedAt = Date.now();
      await Promise.all([
        AsyncStorage.setItem(ASYNC_STORAGE_KEYS.ACCESS_TOKEN, refreshed.access_token),
        AsyncStorage.setItem(ASYNC_STORAGE_KEYS.REFRESH_TOKEN, refreshed.refresh_token),
        AsyncStorage.setItem(ASYNC_STORAGE_KEYS.TOKEN_TYPE, refreshed.token_type),
        AsyncStorage.setItem(ASYNC_STORAGE_KEYS.EXPIRES_IN, String(refreshed.expires_in)),
        AsyncStorage.setItem(ASYNC_STORAGE_KEYS.TOKEN_ISSUED_AT, String(newIssuedAt)),
      ]);
      set({
        accessToken: refreshed.access_token,
        refreshToken: refreshed.refresh_token,
        tokenType: refreshed.token_type,
        expiresIn: refreshed.expires_in,
        tokenIssuedAt: newIssuedAt,
        isAuthenticated: true,
      });
      return true;
    } catch (error) {
      console.warn('Failed to refresh token:', error);
      return false;
    }
  },
  logout: async () => {
    await Promise.all([
      AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.ACCESS_TOKEN),
      AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.REFRESH_TOKEN),
      AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.TOKEN_TYPE),
      AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.EXPIRES_IN),
      AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.TOKEN_ISSUED_AT),
      AsyncStorage.removeItem(ASYNC_STORAGE_KEYS.NICKNAME),
    ]);
    set({
      accessToken: null,
      refreshToken: null,
      tokenType: null,
      expiresIn: null,
      nickname: null,
      tokenIssuedAt: null,
      isAuthenticated: false,
    });
  },
}));
