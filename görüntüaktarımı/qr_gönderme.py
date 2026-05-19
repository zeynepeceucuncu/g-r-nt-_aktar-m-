import cv2
from picamera2 import Picamera2
from qreader import QReader
import threading
import queue
import time
from datetime import datetime
import subprocess
import signal

from pymavlink import mavutil #mavlink kütüphane

#Mavlink değişkenler
serial_port="udp:127.0.0.1:14550"
baud_rate=115200
mavlink_connection = None


#mavlink bağlantı kurulması
def get_mavlink_connection():
    global mavlink_connection
    if mavlink_connection is None:
        mavlink_connection = mavutil.mavlink_connection(serial_port, baud=baud_rate)
        mavlink_connection.wait_heartbeat()
    return mavlink_connection

connected=get_mavlink_connection()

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

# FFmpeg başlat
ffmpeg_cmd = [
    'ffmpeg',
    '-f', 'rawvideo',
    '-pix_fmt', 'rgb24',
    '-s', '640x480',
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

#ffmpeg_process = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

# Global QR metni ve kilit
qr_text_lock = threading.Lock()
qr_text_shared = ""

# QR kod okuma thread fonksiyonu
def qr_reader_loop(q):
    global qr_text_shared
    qreader = QReader(model_size="n")
    while running:
        try:
            frame = q.get(timeout=1)
            decoded = qreader.detect_and_decode(image=frame)
            if decoded and decoded[0]:
                with qr_text_lock:
                    qr_text_shared = decoded[0]
        except queue.Empty:
            continue

# Thread için kuyruk
frame_queue = queue.Queue(maxsize=5)
qr_thread = threading.Thread(target=qr_reader_loop, args=(frame_queue,), daemon=True)
qr_thread.start()

# Kamera başlat
picam2 = Picamera2()
camera_config = picam2.create_video_configuration(main={"size": (640, 480), "format": "RGB888"})
picam2.configure(camera_config)
picam2.start()
time.sleep(2)

# FPS ayarı
target_fps = 30
frame_interval = 1.0/ target_fps
last_frame_time = time.time()

# FPS hesaplaması için
fps_display = 0
fps_last_calc_time = time.time()
frame_count = 0

while running:
    now = time.time()
    
    #mavlink mesajını alma
    msg=connected.recv_match(type='STATUSTEXT',blocking=True)
    
    if now - last_frame_time >= frame_interval:
        frame = picam2.capture_array()
        #rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # QR okumaya göndermek için kuyruğa at
        if msg is not None and msg.text=="Starting Downline-45!":
            while not frame_queue.empty():
                 frame_queue.get()
            frame_queue.put(frame.copy())

        # FPS hesapla
        frame_count += 1
        if now - fps_last_calc_time >= 1.0:
            fps_display = frame_count / (now - fps_last_calc_time)
            fps_last_calc_time = now
            frame_count = 0

        # QR metnini güvenle oku
        with qr_text_lock:
            current_qr_text = qr_text_shared

        # Metni görüntüye ekle (yeni metin varsa)
        if current_qr_text:
            cv2.putText(frame, current_qr_text, (50, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        # Timestamp + FPS ekle
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, timestamp, (10, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.putText(frame, f"FPS: {fps_display:.2f}", (10, 470),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)

        # FFmpeg'e gönder
        """
        try:
            ffmpeg_process.stdin.write(rgb_frame.tobytes())
        except (BrokenPipeError, IOError):
            print("FFmpeg çıkmış olabilir.")
            running = False
            break
        """
        # Görüntüleme (isteğe bağlı)
        cv2.imshow("QR Stream", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            running = False
            break

        last_frame_time = now

# Temizlik
#ffmpeg_process.stdin.close()
#ffmpeg_process.wait()
cv2.destroyAllWindows()
