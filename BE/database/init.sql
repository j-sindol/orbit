-- =============================================
-- PostgreSQL: orbit DB + (없으면) schema 생성 후 전체 DDL
-- =============================================

-- 0) DB 생성 (관리자 권한 필요). 이미 있으면 에러 무시.
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'orbit') THEN
    CREATE DATABASE orbit WITH ENCODING 'UTF8';
  END IF;
END$$;

-- 0) 개발용: orbit 스키마 전체 삭제 후 재생성
DROP SCHEMA IF EXISTS orbit CASCADE;

-- 1) 스키마 생성 및 기본 스키마로 설정
CREATE SCHEMA IF NOT EXISTS orbit;
SET search_path TO orbit, public;

-- 2) ENUM 타입 정의
CREATE TYPE gender_enum AS ENUM ('M', 'F');
CREATE TYPE user_role_enum AS ENUM ('CHILD', 'ASSISTANT');
CREATE TYPE image_usage_enum AS ENUM ('USER', 'DEVICE');
CREATE TYPE media_type_enum AS ENUM ('IMAGE');
CREATE TYPE event_type_enum AS ENUM ('EMOTION', 'VOICE_PLAY');
CREATE TYPE status_type_enum AS ENUM ('HEARTBEAT', 'SENSOR_STATUS');

-- 3) updated_at 자동 갱신 트리거 함수
CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- =============================================
-- [1] 독립적 테이블
-- =============================================

CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY,
  device_id INT NULL,
  email VARCHAR(255) NOT NULL UNIQUE,
  pw TEXT NOT NULL,
  name VARCHAR(50),
  nickname VARCHAR(50) NOT NULL,
  birth DATE,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE auth_refresh_tokens (
  id SERIAL PRIMARY KEY,
  user_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token_hash TEXT NOT NULL UNIQUE,
  expires_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_auth_refresh_tokens_user_id ON auth_refresh_tokens(user_id);
CREATE INDEX idx_auth_refresh_tokens_expires_at ON auth_refresh_tokens(expires_at);


-- =============================================
-- [2] 1차 의존 테이블
-- =============================================

CREATE TABLE IF NOT EXISTS devices (
  id SERIAL PRIMARY KEY,
  serial_no VARCHAR(64) NOT NULL UNIQUE,
  model_name VARCHAR(64) NOT NULL,
  firmware_version VARCHAR(32) NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS daily_reports (
  id SERIAL PRIMARY KEY,
  device_id INT NULL REFERENCES devices(id) ON DELETE CASCADE,
  ts TIMESTAMPTZ NOT NULL,
  report_text TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE users
  ADD CONSTRAINT fk_users_device_id
  FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE SET NULL;

CREATE TABLE IF NOT EXISTS metas (
  id SERIAL PRIMARY KEY,
  device_id INT NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
  media_type media_type_enum NOT NULL,
  file_url VARCHAR(1024) NOT NULL,
  file_size BIGINT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================
-- [3] 기기 하위 의존 테이블
-- =============================================

CREATE TABLE IF NOT EXISTS device_status_logs (
  id BIGSERIAL PRIMARY KEY,
  device_id INT NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
  battery_percent SMALLINT,
  is_online BOOLEAN,
  is_driving BOOLEAN,
  payload JSONB NOT NULL,
  status_type TEXT NOT NULL,	-- 추후 타입 변경: status_type_enum,
  ts TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_status_device_ts
  ON device_status_logs(device_id, ts DESC);

CREATE TABLE IF NOT EXISTS device_event_logs (
  id BIGSERIAL PRIMARY KEY,
  device_id INT NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
  payload JSONB NOT NULL,
  event_type TEXT NOT NULL,		-- 추후 타입 변경: event_type_enum,
  event_id TEXT,                -- 장치가 보내주면 중복 방지 가능(권장)
  ts TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_events_device_ts
  ON device_event_logs(device_id, ts DESC);

-- event_id가 존재한다면 중복 방지(옵션)
CREATE UNIQUE INDEX IF NOT EXISTS uq_device_events_event_id
  ON device_event_logs(device_id, event_id)
  WHERE event_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS voice_chat_sessions (
  id BIGSERIAL PRIMARY KEY,
  device_id INT REFERENCES devices(id) ON DELETE SET NULL,
  started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  ended_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================
-- [4] 심화 의존 테이블
-- =============================================

CREATE TABLE IF NOT EXISTS voice_chat_messages (
  id BIGSERIAL PRIMARY KEY,
  session_id BIGINT NOT NULL REFERENCES voice_chat_sessions(id) ON DELETE CASCADE,
  role user_role_enum NOT NULL,
  msg TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS images (
  id SERIAL PRIMARY KEY,
  device_id INT NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
  device_event_log_id BIGINT REFERENCES device_event_logs(id) ON DELETE SET NULL,
  usage_role image_usage_enum NOT NULL,
  caption TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================
-- [5] 순환 참조 해결 테이블
-- =============================================

CREATE TABLE IF NOT EXISTS children (
  id SERIAL PRIMARY KEY,
  device_id INT NULL REFERENCES devices(id) ON DELETE CASCADE,
  image_id INT REFERENCES images(id) ON DELETE SET NULL,
  name VARCHAR(50) NOT NULL,
  birth DATE NOT NULL,
  gender gender_enum NOT NULL,
  notes TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================
-- [6] Trigger 적용
-- =============================================

CREATE TRIGGER update_users_modtime
BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER update_auth_refresh_tokens_modtime
BEFORE UPDATE ON auth_refresh_tokens FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER update_devices_modtime
BEFORE UPDATE ON devices FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER update_daily_reports_modtime
BEFORE UPDATE ON daily_reports FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER update_metas_modtime
BEFORE UPDATE ON metas FOR EACH ROW EXECUTE FUNCTION update_timestamp();

-- CREATE TRIGGER update_device_status_logs_modtime
-- BEFORE UPDATE ON device_status_logs FOR EACH ROW EXECUTE FUNCTION update_timestamp();

-- CREATE TRIGGER update_device_event_logs_modtime
-- BEFORE UPDATE ON device_event_logs FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER update_voice_chat_sessions_modtime
BEFORE UPDATE ON voice_chat_sessions FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER update_voice_chat_messages_modtime
BEFORE UPDATE ON voice_chat_messages FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER update_images_modtime
BEFORE UPDATE ON images FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER update_children_modtime
BEFORE UPDATE ON children FOR EACH ROW EXECUTE FUNCTION update_timestamp();

-- 시연용 기기 데이터
INSERT INTO devices (serial_no, model_name, firmware_version) VALUES ('A304-DEV-0001', 'OrbitCare-V1', 'v1.0');