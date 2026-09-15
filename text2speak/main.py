import asyncio, edge_tts, sanotts
# from sanotts import Engine
import soundfile as sf
import subprocess


output_file = "output.mp3"


def main_():
	# Tổng hợp giọng nói (trả về numpy audio)
	audio = sanotts.synthesize(
		text="Xin chào thế giới, đây là giọng đọc tiếng Việt với tốc độ tùy chỉnh!",
		voice="vi",
		# length_scale=0.85, #  0.85: nói nhanh hơn ~15% (nếu muốn nói chậm, đặt ví dụ 1.25)
		# noise_scale=0.667, #  Độ biểu cảm ngữ điệu (mặc định)
		# noise_w=0.8 #  Biến thiên nhịp ngắt nghỉ
	)
	sf.write("temp.wav", audio, 24000)
	subprocess.run(["ffmpeg", "-y", "-i", "temp.wav", "-b:a", "192k", output_file])

	# Hoặc dùng voice heart / heart-nano
	# audio = sanotts.synthesize("Hello world", voice="heart-nano")
	
	# engine = Engine()
	# engine.save(
	# 	text="Xin chào thế giới!",
	# 	voice="vi",
	# 	output_path=output_file
	# )

async def main():
    # 1. Đọc và kiểm tra file
    try:
        with open("docu.txt", "r", encoding="utf-8") as f:
            text = f.read().strip()
    except FileNotFoundError:
        print("Không tìm thấy file docu.txt!")
        return

    if not text:
        print("Lỗi: File docu.txt đang rỗng!")
        return

    voice = "vi-VN-HoaiMyNeural"  # "vi-VN-NamMinhNeural"    

    print(f"Bắt đầu chuyển đổi ({len(text)} ký tự)...")

    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        # rate="+15%",
        #  pitch="-20Hz"
        # volume="+0%"     # Giữ nguyên âm lượng gốc
    )

    await communicate.save(output_file)
    """with open(output_file, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                print(f"Từ: {chunk['text']} | {chunk['offset']/10_000_000:.2f}s")"""

    print(f"Hoàn thành! Đã lưu: {output_file}")

if __name__ == "__main__":
    main_()
    # asyncio.run(main())
    
