import matplotlib.patches as patches
import matplotlib.pyplot as plt

# Cấu hình font chữ chuẩn sách giáo khoa (giống hình Direct Form I / II của nhóm)
plt.rcParams["mathtext.fontset"] = "cm"
plt.rcParams["font.family"] = "serif"


def draw_transposed_form(filename="transposed_form_clean.png"):
  fig, ax = plt.subplots(figsize=(6.8, 6.2))
  ax.set_xlim(0.2, 9.8)
  ax.set_ylim(0.3, 8.8)
  ax.set_aspect("equal")
  ax.axis("off")

  # Tọa độ các trục chính
  x_in = 1.6
  x_b = 3.2
  x_mid = 5.0
  x_a = 6.8
  x_out = 8.4

  # Tọa độ các tầng ngang (Tầng 0, 1, 2 và tầng đáy K)
  y_levels = [8.0, 5.8, 3.6, 0.9]

  def draw_arrow(x1, y1, x2, y2):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.55,head_width=0.3",
            color="black",
            lw=1.2,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=2,
    )

  def draw_gain(x, y, label, direction="right"):
    w, h = 0.34, 0.32
    if direction == "right":
      pts = [[x - w, y + h], [x - w, y - h], [x + w, y]]
    else:
      pts = [[x + w, y + h], [x + w, y - h], [x - w, y]]
    tri = patches.Polygon(
        pts, closed=True, facecolor="white", edgecolor="black", lw=1.2, zorder=3
    )
    ax.add_patch(tri)
    ax.text(x, y + 0.42, label, ha="center", va="bottom", fontsize=16)

  def draw_adder(x, y):
    r = 0.28
    circ = patches.Circle(
        (x, y), r, facecolor="white", edgecolor="black", lw=1.2, zorder=3
    )
    ax.add_patch(circ)
    ax.plot([x - 0.16, x + 0.16], [y, y], "k-", lw=1.1, zorder=4)
    ax.plot([x, x], [y - 0.16, y + 0.16], "k-", lw=1.1, zorder=4)

  def draw_delay(x, y, w_label, label_dy=0.45):
    s = 0.34
    box = patches.Rectangle(
        (x - s, y - s),
        2 * s,
        2 * s,
        facecolor="white",
        edgecolor="black",
        lw=1.2,
        zorder=3,
    )
    ax.add_patch(box)
    ax.text(x, y, r"$z^{-1}$", ha="center", va="center", fontsize=15)
    ax.text(x + 0.48, y + label_dy, w_label, ha="left", va="center", fontsize=15)

  # 1. Đường ngõ vào x(n) và trục rẽ nhánh bên trái
  draw_arrow(0.8, y_levels[0], x_b - 0.34, y_levels[0])
  ax.text(0.45, y_levels[0], r"$x(n)$", ha="center", va="center", fontsize=16)
  ax.plot([x_in, x_in], [y_levels[0], 2.75], "k-", lw=1.2, zorder=1)
  ax.plot([x_in, x_in], [1.95, y_levels[3]], "k-", lw=1.2, zorder=1)

  # 2. Đường ngõ ra y(n) và trục hồi tiếp bên phải
  draw_arrow(x_mid + 0.28, y_levels[0], 9.2, y_levels[0])
  ax.text(9.55, y_levels[0], r"$y(n)$", ha="center", va="center", fontsize=16)
  ax.plot([x_out, x_out], [y_levels[0], 2.75], "k-", lw=1.2, zorder=1)
  ax.plot([x_out, x_out], [1.95, y_levels[3]], "k-", lw=1.2, zorder=1)

  # 3. Vẽ các tầng ngang
  b_labels = [r"$b_0$", r"$b_1$", r"$b_2$", r"$b_K$"]
  a_labels = ["", r"$-a_1$", r"$-a_2$", r"$-a_K$"]

  for idx, y in enumerate(y_levels):
    if idx > 0:
      draw_arrow(x_in, y, x_b - 0.34, y)
    draw_gain(x_b, y, b_labels[idx], direction="right")
    draw_arrow(x_b + 0.34, y, x_mid - 0.28, y)

    draw_adder(x_mid, y)

    if idx > 0:
      draw_arrow(x_out, y, x_a + 0.34, y)
      draw_gain(x_a, y, a_labels[idx], direction="left")
      draw_arrow(x_a - 0.34, y, x_mid + 0.28, y)

  # 4. Vẽ các khối trễ z^-1 và đường nối dọc
  # Tầng 1: w_1(n)
  y_z1 = (y_levels[0] + y_levels[1]) / 2
  ax.plot([x_mid, x_mid], [y_levels[1] + 0.28, y_z1 - 0.34], "k-", lw=1.2)
  draw_arrow(x_mid, y_z1 + 0.34, x_mid, y_levels[0] - 0.28)
  draw_delay(x_mid, y_z1, r"$w_1(n)$")

  # Tầng 2: w_2(n)
  y_z2 = (y_levels[1] + y_levels[2]) / 2
  ax.plot([x_mid, x_mid], [y_levels[2] + 0.28, y_z2 - 0.34], "k-", lw=1.2)
  draw_arrow(x_mid, y_z2 + 0.34, x_mid, y_levels[1] - 0.28)
  draw_delay(x_mid, y_z2, r"$w_2(n)$")

  # [MỚI] Mũi tên từ trên dấu ba chấm chỉ lên đáy bộ cộng tầng b_2 / -a_2
  draw_arrow(x_mid, 2.75, x_mid, y_levels[2] - 0.28)

  # Dấu ba chấm dọc (⋮)
  for x_dot in [x_in, x_b, x_mid, x_a, x_out]:
    ax.text(x_dot, 2.38, r"$\vdots$", ha="center", va="center", fontsize=18)

  # [SỬA] Khối trễ cuối cùng w_K(n): bỏ đầu mũi tên bị đè, chỉ dùng đoạn thẳng nối lên dưới dấu ba chấm
  y_zk = 1.62
  ax.plot([x_mid, x_mid], [y_levels[3] + 0.28, y_zk - 0.34], "k-", lw=1.2)
  ax.plot([x_mid, x_mid], [y_zk + 0.34, 2.12], "k-", lw=1.2)
  draw_delay(x_mid, y_zk, r"$w_K(n)$", label_dy=0.42)

  plt.tight_layout(pad=0.2)
  plt.savefig(filename, dpi=300, bbox_inches="tight")
  print("Đã xuất ảnh:", filename)


if __name__ == "__main__":
  draw_transposed_form()