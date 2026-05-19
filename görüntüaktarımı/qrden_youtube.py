import cv2
import subprocess
import time
from datetime import datetime
import signal

running = True

def signal_handler(sig, frame):
    global running
    print("Çıkılıyor...")
    running = False

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# RTMP ayarları
YOUTUBE_STREAM_KEY = "fcuk-9377-j6y7-wpuy-34ux"
RTMP_URL = f"rtmp://a.rtmp.youtube.com/live2/{YOUTUBE_STREAM_KEY}"

# FFmpeg UDP çıkış ayarı (Mac kamera, frame'leri stdin'den alır)
ffmpeg_cmd = [
   'ffmpeg',
    '-f', 'rawvideo',
    '-pix_fmt', 'rgb24',
    '-s', '1920x1080',#'-s', '640x480',
    '-r', '30',
    '-i', '-',
    '-f', 'lavfi',
    '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100',
    '-shortest',
    '-c:v', 'libx264',
    '-preset', 'veryfast',
    '-pix_fmt', 'yuv420p',
    '-g', '60',
    '-b:v', '3000k',
    '-c:a', 'aac',
    '-b:a', '128k',
    '-ar', '44100',
    '-ac', '2',
    '-f', 'flv',
    RTMP_URL
]

ffmpeg_process = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

# Kamera başlat
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

# FPS ayarı
target_fps = 30
frame_interval = 1.0 / target_fps
last_frame_time = time.time()

fps_display = 0
fps_last_calc_time = time.time()
frame_count = 0

while running:
    now = time.time()
    if now - last_frame_time >= frame_interval:
        ret, frame = cap.read()
        if not ret:
            print("Kamera görüntüsü alınamadı.")
            break

        # FPS hesapla
        frame_count += 1
        if now - fps_last_calc_time >= 1.0:
            fps_display = frame_count / (now - fps_last_calc_time)
            fps_last_calc_time = now
            frame_count = 0

        # Timestamp + FPS overlay
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, timestamp, (10, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.putText(frame, f"FPS: {fps_display:.2f}", (10, 460),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)

        # FFmpeg'e gönder
        try:
            ffmpeg_process.stdin.write(frame.tobytes())
        except (BrokenPipeError, IOError):
            print("FFmpeg çıkmış olabilir.")
            running = False
            break

        # Görüntüleme
        cv2.imshow("Local Camera Stream", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            running = False
            break

        last_frame_time = now

# Temizlik
cap.release()
ffmpeg_process.stdin.close()
ffmpeg_process.wait()
cv2.destroyAllWindows()
