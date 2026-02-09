import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
import vlc
import json
import sys
import time
import threading # 상태 감시를 위한 쓰레드 추가

# 1. 설정 정보
MQTT_HOST = "i14a304.p.ssafy.io"
MQTT_PORT = 8000
MQTT_USER = "a304"
MQTT_PW = "a304"
MQTT_TOPIC = "/dialog/conversation_status"

VIDEO_FILES = {
    "intro": "/home/pi/video/init.mov",
    "robots": "/home/pi/video/talk.mov",
    "kids": "/home/pi/video/listen.mov"
}

# 2. VLC 초기화
vlc_opts = '--fullscreen --no-osd --no-video-title-show --avcodec-hw=none --no-xlib'
instance = vlc.Instance(vlc_opts)
player = instance.media_player_new()

def play_logic(video_key, is_loop=False):
    """영상을 재생하는 핵심 함수"""
    try:
        if video_key in VIDEO_FILES:
            # player.set_pause(1) # 잠시 일시정지
            
            # media = instance.media_new(VIDEO_FILES[video_key])
            # if is_loop:
            #     media.add_option('input-repeat=65535')
            # else:
            #     media.add_option('input-repeat=0')
            
            # # 2. 미디어 교체
            # player.set_media(media)
            # player.play()
            
            # # 3. 전체화면을 '즉시' 재호출 (터미널이 보일 틈을 주지 않음)
            # player.set_fullscreen(True) 
            
            # # 4. 재생이 안정화될 때까지 짧게 대기하며 전체화면 고정
            # time.sleep(0.1)
            # player.set_fullscreen(True)

            player.set_pause(1) 
            time.sleep(0.08) # 친구가 정한 골든 타임!

            media = instance.media_new(VIDEO_FILES[video_key])
            if is_loop:
                media.add_option('input-repeat=65535')
            else:
                media.add_option('input-repeat=0')
                
            player.set_media(media)
            player.play()
            
            # 2. 재생 시작 후 전체화면 즉시 강제 (터미널 노출 방지)
            player.set_fullscreen(True)
            print(f"[Action] {video_key} 재생 (Loop: {is_loop})")
    except Exception as e:
        print(f"재생 오류: {e}")

# 3. [핵심] 상태 감시 쓰레드 (2중 안전장치)
def monitor_playback():
    """0.5초마다 플레이어 상태를 체크하여 영상이 끝났으면 인트로로 복귀"""
    while True:
        try:
            state = player.get_state()
            # 영상이 끝났거나(Ended), 멈췄거나(Stopped), 에러가 난 경우
            if state in [vlc.State.Ended, vlc.State.Stopped, vlc.State.Error]:
                # 현재 설정된 미디어가 인트로가 아닌데 끝난 경우에만 복귀
                curr_media = player.get_media()
                if curr_media:
                    mrl = curr_media.get_mrl()
                    if "init.mov" not in mrl:
                        print("[Monitor] 영상 종료 감지 -> 인트로 자동 복귀")
                        play_logic("intro", is_loop=True)
        except Exception as e:
            print(f"Monitor Error: {e}")
        time.sleep(0.5)

# 4. MQTT 설정
def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())
        status = data.get("status")
        if status in ["kids", "robots"]:
            print(f"[MQTT] {status} 수신! 즉시 전환")
            play_logic(status, is_loop=False)
    except Exception as e:
        print(f"MQTT 파싱 오류: {e}")

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("MQTT Connected Success!")
        client.subscribe(MQTT_TOPIC)

client = mqtt.Client(CallbackAPIVersion.VERSION2)
client.username_pw_set(MQTT_USER, MQTT_PW)
client.on_connect = on_connect
client.on_message = on_message

if __name__ == "__main__":
    try:
        client.connect(MQTT_HOST, MQTT_PORT, 60)
        
        # 시작 시 인트로 재생
        play_logic("intro", is_loop=True)
        
        # [핵심] 상태 감시 쓰레드 시작
        monitor_thread = threading.Thread(target=monitor_playback, daemon=True)
        monitor_thread.start()
        
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n프로그램 종료")