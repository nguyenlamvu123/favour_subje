import matplotlib.pyplot as plt
import matplotlib.animation as animation
import numpy as np

# Thiết lập figure
fig, ax = plt.subplots(figsize=(8, 5))
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.set_aspect('equal')
ax.axis('off') # Ẩn trục tọa độ để video trông chuyên nghiệp hơn

# --- KHỞI TẠO NGƯỜI QUE 1 (Bên trái - Nhảy) ---
h1, = ax.plot([], [], 'o', markersize=12, color='blue')
b1, = ax.plot([], [], 'k-', lw=2)
la1, = ax.plot([], [], 'k-', lw=2)
ra1, = ax.plot([], [], 'k-', lw=2)
ll1, = ax.plot([], [], 'k-', lw=2)
rl1, = ax.plot([], [], 'k-', lw=2)

# --- KHỞI TẠO NGƯỜI QUE 2 (Bên phải - Vẫy tay) ---
h2, = ax.plot([], [], 'o', markersize=12, color='red')
b2, = ax.plot([], [], 'k-', lw=2)
la2, = ax.plot([], [], 'k-', lw=2)
ra2, = ax.plot([], [], 'k-', lw=2)
ll2, = ax.plot([], [], 'k-', lw=2)
rl2, = ax.plot([], [], 'k-', lw=2)

def init():
    # Reset tất cả các bộ phận của cả 2 người
    artists = [h1, b1, la1, ra1, ll1, rl1, h2, b2, la2, ra2, ll2, rl2]
    for art in artists:
        art.set_data([], [])
    return artists

def animate(i):
    # --- NGƯỜI QUE 1: NHẢY (X=3) ---
    x1 = 3
    y_jump = 1 * np.abs(np.sin(i * 0.15)) # Nhảy nhanh hơn chút
    base_y1 = 3 + y_jump
    
    h1.set_data([x1], [base_y1 + 1.5])
    b1.set_data([x1, x1], [base_y1, base_y1 + 1.1])
    la1.set_data([x1, x1 - 0.7], [base_y1 + 0.9, base_y1 + 1.4]) # Giơ tay lên khi nhảy
    ra1.set_data([x1, x1 + 0.7], [base_y1 + 0.9, base_y1 + 1.4])
    ll1.set_data([x1, x1 - 0.4], [base_y1, base_y1 - 0.7])
    rl1.set_data([x1, x1 + 0.4], [base_y1, base_y1 - 0.7])

    # --- NGƯỜI QUE 2: VẪY TAY (X=7) ---
    x2 = 7
    base_y2 = 3 # Đứng yên tại chỗ
    wave = 0.8 * np.sin(i * 0.2) # Chuyển động vẫy tay
    
    h2.set_data([x2], [base_y2 + 1.5])
    b2.set_data([x2, x2], [base_y2, base_y2 + 1.1])
    la2.set_data([x2, x2 - 0.8], [base_y2 + 0.9, base_y2 + 0.4]) # Tay trái để xuôi
    # Tay phải vẫy (thay đổi tọa độ y của bàn tay)
    ra2.set_data([x2, x2 + 0.8], [base_y2 + 0.9, base_y2 + 1.2 + wave]) 
    ll2.set_data([x2, x2 - 0.5], [base_y2, base_y2 - 0.8])
    rl2.set_data([x2, x2 + 0.5], [base_y2, base_y2 - 0.8])

    return [h1, b1, la1, ra1, ll1, rl1, h2, b2, la2, ra2, ll2, rl2]

# Tạo animation
ani = animation.FuncAnimation(fig, animate, init_func=init, frames=120, interval=50, blit=True)

# Lưu video
try:
    ani.save("two_stickmen.mp4", writer="ffmpeg", fps=24)
    print("Video đã được tạo thành công với 2 người que!")
except Exception as e:
    print(f"Lỗi: {e}. Đang thử lưu dưới dạng .gif...")
    ani.save("two_stickmen.gif", writer="pillow")
