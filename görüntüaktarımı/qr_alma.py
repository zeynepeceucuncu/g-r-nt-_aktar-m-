import cv2
import numpy as np
import subprocess
from qreader import QReader
import time

# QReader instance
qreader = QReader()

# YouTube stream URL'sini buraya yapıştır (yt-dlp ile aldığın tam link)
stream_url = "https://manifest.googlevideo.com/api/manifest/hls_playlist/expire/1752159367/ei/J4BvaJf1F_ihzPsPt-fh6AY/ip/2a00:1d34:3055:9401:1dbc:fc18:8c4c:b67c/id/Kj09jPwa954.1/itag/301/source/yt_live_broadcast/requiressl/yes/ratebypass/yes/live/1/sgoap/gir%3Dyes%3Bitag%3D140/sgovp/gir%3Dyes%3Bitag%3D299/rqh/1/hls_chunk_host/rr6---sn-u0g3uxax3-pnu6.googlevideo.com/xpc/EgVo2aDSNQ%3D%3D/bui/AY1jyLOXKnEtPBdXTfnkqKUIZ8PRA1HCqRz61nx0PT3pSEUtcca6GZ-ZxhX_HGWclvablQSCu4PL4Yg0/spc/l3OVKUlg2vyzGtxfrtC0ScpxS0mJSG26TmSgpZNN5MOcpext7y9TW6OdmFtiqRhRsavPUB5Q9k0/vprv/1/playlist_type/LIVE/initcwndbps/2123750/met/1752137768,/mh/pQ/mm/44/mn/sn-u0g3uxax3-pnu6/ms/lva/mv/m/mvi/6/pcm2cms/yes/pl/46/rms/lva,lva/dover/11/pacing/0/keepalive/yes/fexp/51355912,51469039,51476174/mt/1752137320/sparams/expire,ei,ip,id,itag,source,requiressl,ratebypass,live,sgoap,sgovp,rqh,xpc,bui,spc,vprv,playlist_type/sig/AJfQdSswRgIhAJtU13C3tDvH1j0apPvU-hXknpJWhDNYj0KXgNjL1fGJAiEA0CbrLYyBSKI5DvwxrnAeUxit2e6dtr-O2pzEgpDM4rg%3D/lsparams/hls_chunk_host,initcwndbps,met,mh,mm,mn,ms,mv,mvi,pcm2cms,pl,rms/lsig/APaTxxMwRgIhAPwJA_jW5dHrdqs2z_rnZCHdQSGpbIpMvbHmHvoKdSUXAiEA5SiBi5P1W2ZOFWztHoq1DxBPIuynGAFR9B083wGohFk%3D/playlist/index.m3u8"
# ffmpeg komutu görüntüyü kare kare alıyor
ffmpeg_cmd = [
    "ffmpeg",
    "-i", stream_url,
    "-vsync", "0",
    "-fflags", "nobuffer",#düşük gecikme için
     "-f", "rawvideo",
    "-pix_fmt", "bgr24",
    "-vf", "scale=1280:720",
    "-"
]


# ffmpeg süreci başlat
process = subprocess.Popen(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

# Yayının çözünürlüğü ile aynı olmayınca görüntü iyi gelmiyor sarı oluyor
width = 1280

height = 720
frame_size = width * height * 3

prev_time = time.time()

while True:
    # ffmpeg'den bir kare oku
    raw_frame = process.stdout.read(frame_size)
    if not raw_frame:
        break  # Yayın bittiğinde döngüden çık

    # Ham veriyi numpy array olarak yeniden şekillendir
    frame = np.frombuffer(raw_frame, dtype=np.uint8).reshape((height, width, 3))

    # FPS hesaplama
    current_time = time.time()
    fps = 1 / (current_time - prev_time)
    prev_time = current_time

    # BGR -> RGB
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    # QR kodu çöz
    decoded_text = qreader.detect_and_decode(image=rgb_frame)

    # QR kod varsa ekrana yaz
    if decoded_text:
        cv2.putText(rgb_frame, decoded_text[0], (50, 50), cv2.FONT_HERSHEY_SIMPLEX,
                    1, (0, 255, 0), 2, cv2.LINE_AA)

    # FPS değerini yaz
    cv2.putText(rgb_frame, f"FPS: {fps:.2f}", (10, height - 10), cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (255, 0, 0), 2, cv2.LINE_AA)

    # Ekranda göster
    cv2.imshow("QR Code Reader", rgb_frame)

    # 'q' tuşuna basınca çık
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break


process.terminate()#ffmpeg'i sonlandırır
cv2.destroyAllWindows()
