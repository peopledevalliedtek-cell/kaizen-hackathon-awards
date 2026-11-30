"""
แยกชั้นภาพหุ่นยนต์ ALLIED-TEK (ภาพ Reference) เพื่อทำ Animation 2D:
  robot.webp  = ตัวหุ่น (ไม่มีปลอกแขน+มือขวา, ตาถูกถมเป็นสีดำ)
  arm.webp    = ปลอกแขน+มือที่โบก (อยู่หลังตัวหุ่น หมุนรอบศอก)
  eyes.png    = ไฟ LED ตาสีแดง (ใช้กระพริบ/เรืองแสง)
ใช้: python3 tools/make_robot_layers.py cutout.png outdir   (cutout.png = ภาพหุ่นลบพื้นหลังแล้ว ขนาด 864x1152)
พิมพ์ค่า CSS (จุดหมุนศอก/ตา) ให้เอาไปใส่ login.css
"""
import sys, json
import numpy as np
import cv2
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
CW, CH = 1220, 1240                       # canvas = 2 เท่าของ 610x620 (สัดส่วนเดียวกับกรอบหุ่นยนต์ในหน้า Login)
PIVOT = (627.0, 527.0)                    # ศอกขวา (พิกัดภาพต้นฉบับ 864x1152)
# รูปหลายเหลี่ยมของ "ปลอกแขน + มือ" (พิกัดภาพต้นฉบับ) — ตัดตามขอบปลอกแขนที่ทับข้อต่อศอก
ARM_POLY = np.array([(300, 650), (300, 260), (340, 100), (864, 100), (864, 700), (780, 760), (700, 790), (672, 537),
                     (655, 533), (640, 520), (627, 480)], dtype=np.int32)
ARM_POLY = np.array([(520 + x / 3, 250 + y / 3) for x, y in
                     [(300, 650), (300, 60), (840, 60), (840, 700), (610, 760), (540, 830), (450, 860), (380, 845), (330, 800), (305, 740)]], dtype=np.float32)

im = np.array(Image.open(src).convert("RGBA"))
H, W = im.shape[:2]
a = im[..., 3]
a = np.where(a < 40, 0, a).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats((a > 0).astype(np.uint8), 8)
keep = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
a = np.where(lab == keep, a, 0).astype(np.uint8)
a = cv2.erode(a, np.ones((3, 3), np.uint8), iterations=1)         # กินขอบมืด ๆ จากพื้นหลังดำ
a = cv2.GaussianBlur(a, (3, 3), 0)
im[..., 3] = a
ys, xs = np.where(a > 10)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
print("bbox", x0, y0, x1, y1)

# ---------- ตา: พิกเซลแดงสดบริเวณหัว ----------
rgb = im[..., :3].astype(int)
red = (rgb[..., 0] > 120) & (rgb[..., 0] - np.maximum(rgb[..., 1], rgb[..., 2]) > 70)
head = np.zeros_like(red); head[200:340, 320:540] = True
eye = (red & head).astype(np.uint8)
eye = cv2.morphologyEx(eye, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, lab, st, cen = cv2.connectedComponentsWithStats(eye, 8)
big = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 300]
print("eye comps", [(i, st[i, cv2.CC_STAT_AREA], cen[i].round(1).tolist()) for i in big])
eye_core = np.isin(lab, big).astype(np.uint8)
eye_soft = cv2.GaussianBlur(cv2.dilate(eye_core, np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 3)
eye_soft = np.clip(eye_soft * 1.4, 0, 1)
ecx, ecy = np.mean([cen[i] for i in big], 0)

# ---------- แยกชั้น ----------
poly = ARM_POLY.copy()
armm = np.zeros((H, W), np.uint8); cv2.fillPoly(armm, [np.round(poly).astype(np.int32)], 1)
arm_d = cv2.dilate(armm, np.ones((5, 5), np.uint8))

body = im.copy()
body[..., 3] = np.where(armm > 0, 0, im[..., 3])
# ถมตาในชั้นตัวหุ่นด้วยสีกระจกดำ (แล้วฟีเธอร์)
vis = np.array([14, 14, 18], np.float32)
m = eye_soft[..., None]
body[..., :3] = (body[..., :3] * (1 - m) + vis * m).astype(np.uint8)

# ---------- แยกหัว (หมุน/พยักหน้าได้): แถวที่สูงกว่าคางและอยู่ในช่วงหัว ----------
HEAD_Y, HEAD_X0, HEAD_X1 = 388, 280, 600
NECK_X0, NECK_X1 = 400, 468
headm = np.zeros((H, W), bool); headm[:HEAD_Y, HEAD_X0:HEAD_X1] = True
head = body.copy(); head[..., 3] = np.where(headm, body[..., 3], 0)
body[..., 3] = np.where(headm, 0, body[..., 3])
# ต่อคอ (ใต้คาง) ขึ้นไปอีกเล็กน้อย กันช่องโหว่ตอนหัวเอียง
for yy in range(HEAD_Y - 14, HEAD_Y):
    body[yy, NECK_X0:NECK_X1] = body[HEAD_Y, NECK_X0:NECK_X1]

arm = im.copy(); arm[..., 3] = np.where(arm_d > 0, im[..., 3], 0)
# ถมช่วง "ใต้ข้อต่อศอก" ด้วยสีเทาของปลอกแขน เพื่อให้หมุนแล้วไม่เห็นรอยขาด (ชั้นนี้อยู่หลังตัวหุ่น)
sleeve = arm[int(PIVOT[1] - 45):int(PIVOT[1] - 5), int(PIVOT[0] + 15):int(PIVOT[0] + 55)]
col = np.median(sleeve[sleeve[..., 3] > 200][:, :3], axis=0).astype(np.uint8)
fill = np.zeros((H, W), np.uint8)
cv2.circle(fill, (int(PIVOT[0]), int(PIVOT[1])), 30, 1, -1)
cv2.line(fill, (int(PIVOT[0]), int(PIVOT[1])), (int(PIVOT[0] + 28), int(PIVOT[1] - 45)), 1, 44)
fillm = (fill > 0) & (arm_d == 0) & (im[..., 3] > 128)      # ถมเฉพาะในรูปร่างเดิมของหุ่น ไม่ให้โผล่นอกเงา
arm[fillm, :3] = col; arm[fillm, 3] = 255

eyes = np.zeros((H, W, 4), np.uint8)
eyes[..., :3] = np.clip(im[..., :3].astype(np.float32) * 1.0, 0, 255).astype(np.uint8)
glow = np.array([255, 40, 52], np.uint8)
eyes[..., :3] = np.where(eye_core[..., None] > 0, eyes[..., :3], glow)
eyes[..., 3] = (np.clip(eye_soft, 0, 1) * 255).astype(np.uint8)

# ---------- วางลงแคนวาส 1220x1240 (สูง 96%, เท้าชิดล่าง 1.5%) ----------
bh = y1 - y0 + 1
s = (CH * 0.955) / bh
ox = CW / 2 - ((x0 + x1) / 2) * s + 8     # จัดกึ่งกลางด้วยลำตัว (เยื้องเล็กน้อยให้สมดุลกับมือที่ยกด้านขวา)
oy = CH * 0.982 - y1 * s
M = np.array([[s, 0, ox], [0, s, oy]], np.float32)


def put(layer):
    p = layer.astype(np.float32).copy()
    p[..., :3] *= (p[..., 3:4] / 255.0)                        # premultiply กันขอบดำ
    w = cv2.warpAffine(p, M, (CW, CH), flags=cv2.INTER_LANCZOS4, borderValue=0)
    al = np.clip(w[..., 3:4], 0, 255)
    c = np.where(al > 0, w[..., :3] / np.maximum(al / 255.0, 1e-3), 0)
    return np.dstack([np.clip(c, 0, 255), al]).astype(np.uint8)


def save(layer, name, **kw):
    Image.fromarray(put(layer), "RGBA").save(f"{out}/{name}", **kw)


save(body, "robot.webp", quality=92, method=6)
save(head, "head.webp", quality=92, method=6)
save(arm, "arm.webp", quality=92, method=6)
save(eyes, "eyes.png", optimize=True)
px = lambda p: (p[0] * s + ox, p[1] * s + oy)
css = {
    "pivot_pct": [round(px(PIVOT)[0] / CW * 100, 2), round(px(PIVOT)[1] / CH * 100, 2)],
    "head_pivot_pct": [round(px((433.0, 392.0))[0] / CW * 100, 2), round(px((433.0, 392.0))[1] / CH * 100, 2)],
    "eyes_pct": [round(px((ecx, ecy))[0] / CW * 100, 2), round(px((ecx, ecy))[1] / CH * 100, 2)],
    "scale": s, "off": [ox, oy],
}
print(json.dumps(css))
