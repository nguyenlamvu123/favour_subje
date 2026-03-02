import datetime
from faster_whisper import WhisperModel
import os

# 1. Cấu hình mô hình
# Với máy bạn, 'base' sẽ chạy cực nhanh, 'small' sẽ chính xác hơn
model_size = "base" 
model = WhisperModel(model_size, device="cpu", compute_type="int8")

def format_timestamp(seconds: float):
    td = datetime.timedelta(seconds=seconds)
    # Định dạng chuẩn SRT: HH:MM:SS,mmm
    total_seconds = int(td.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    millis = int((seconds - total_seconds) * 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"

def generate_subtitle(video_path):
    print(f"🎬 Đang xử lý: {video_path}")
    
    # 2. Nhận diện tiếng nói và chuyển thành văn bản
    # Beam_size=5 giúp tăng độ chính xác
    segments, info = model.transcribe(video_path, beam_size=5)
    
    print(f"🌐 Ngôn ngữ phát hiện được: {info.language} (Độ tin cậy: {info.language_probability:.2f})")

    # 3. Ghi file .srt
    srt_filename = os.path.splitext(video_path)[0] + ".srt"
    with open(srt_filename, "w", encoding="utf-8") as f:
        for i, segment in enumerate(segments):
            start = format_timestamp(segment.start)
            end = format_timestamp(segment.end)
            content = segment.text.strip()
            
            f.write(f"{i + 1}\n{start} --> {end}\n{content}\n\n")
            print(f"[{start}] {content}")

    print(f"✅ Đã tạo xong phụ đề: {srt_filename}")

if __name__ == "__main__":
    video_file = "herculess_02e08.avi" # Thay bằng file của bạn
    if os.path.exists(video_file):
        generate_subtitle(video_file)
    else:
        print("Không tìm thấy file video!")
