"""
ปรับสีหุ่นยนต์ ALLIED-TEK ให้เป็นแดง-ขาว-เงิน-ดำ (ไม่มีฟ้า/ไซแอน) โดยแก้เฉพาะ "สีใน Texture"
  - ไฟ LED สีฟ้า (ตา, แผงอก) -> แดงสว่าง  + สร้าง Emissive map ให้เรืองแสง
  - โลหะ/ข้อต่อสีน้ำเงินเข้ม (slate blue) -> ดำกราไฟต์
  - เปลือกขาวอมฟ้า -> ขาวมุก/เงินเป็นกลาง
รูปทรง (Mesh), UV, Skin, Rig, Animation ไม่ถูกแตะ
ใช้: python3 tools/recolor_robot_red.py in.glb out.glb
"""
import sys, io
import numpy as np
from PIL import Image
from matplotlib.colors import rgb_to_hsv, hsv_to_rgb
from pygltflib import GLTF2, Image as GImage, Texture, BufferView, TextureInfo


def ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grade(rgb):
    hsv = rgb_to_hsv(rgb / 255.0)
    h, s, v = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]
    blue = ss(h, 150, 175) * (1 - ss(h, 250, 275))                  # โทนฟ้า/ไซแอน/น้ำเงิน
    # 1) LED: ไซแอนสว่างและอิ่มสี
    led = blue * ss(s, 0.32, 0.55) * ss(v, 0.50, 0.75) * (1 - ss(h, 205, 225))
    # 2) ที่เหลือที่เป็นโทนฟ้า -> เป็นกลาง (ลดความอิ่มสีเกือบหมด) และโลหะเข้มให้เข้มลงเป็นกราไฟต์
    neutral = blue * (1 - led)
    s2 = s * (1 - 0.92 * neutral)
    dark = neutral * (1 - ss(v, 0.45, 0.8))
    v2 = v * (1 - 0.30 * dark)
    # 3) ขาวอมฟ้าอ่อน ๆ ให้เป็นขาวมุก (ลดสีฟ้าที่เหลือ)
    s2 = np.where((v > 0.8) & (s < 0.2), s2 * 0.3, s2)
    out = np.stack([h / 360, s2, v2], -1)
    # 4) ใส่สีแดงให้ LED
    red_h = 358 / 360.0
    out[..., 0] = np.where(led > 0.02, red_h, out[..., 0])
    out[..., 1] = np.where(led > 0.02, np.maximum(out[..., 1], 0.80 + 0.18 * led), out[..., 1])
    out[..., 2] = np.where(led > 0.02, 0.50 + 0.30 * led, out[..., 2])
    base = (hsv_to_rgb(out) * 255).clip(0, 255).astype(np.uint8)
    emis = (np.array([255, 12, 26]) * (led[..., None] ** 1.5)).clip(0, 255).astype(np.uint8)
    return base, emis, float(led.mean())


def jpeg(a, q):
    b = io.BytesIO()
    Image.fromarray(a).save(b, "JPEG", quality=q, optimize=True)
    return b.getvalue()


def main(src, dst):
    g = GLTF2().load_binary(src)
    blob = g.binary_blob()
    im = g.images[0]
    bv = g.bufferViews[im.bufferView]
    rgb = np.asarray(Image.open(io.BytesIO(blob[bv.byteOffset:bv.byteOffset + bv.byteLength])).convert("RGB"))
    base, emis, frac = grade(rgb.astype(np.float64))
    print(f"LED พิกเซล {frac * 100:.2f}% ของ Texture")
    new_base, new_emis = jpeg(base, 90), jpeg(emis, 85)

    # รวม buffer ใหม่ โดยเปลี่ยนไบต์ของภาพเดิม แล้วเพิ่มภาพ Emissive ต่อท้าย
    chunks, offs, pos = [], [], 0
    for i, v in enumerate(g.bufferViews):
        data = new_base if i == im.bufferView else blob[v.byteOffset:v.byteOffset + v.byteLength]
        pad = (-pos) % 4
        chunks.append(b"\0" * pad)
        pos += pad
        offs.append((pos, len(data)))
        chunks.append(data)
        pos += len(data)
    pad = (-pos) % 4
    chunks.append(b"\0" * pad)
    pos += pad
    e_off = pos
    chunks.append(new_emis)
    pos += len(new_emis)
    for v, (o, l) in zip(g.bufferViews, offs):
        v.byteOffset, v.byteLength = o, l
    g.bufferViews.append(BufferView(buffer=0, byteOffset=e_off, byteLength=len(new_emis)))
    g.images.append(GImage(bufferView=len(g.bufferViews) - 1, mimeType="image/jpeg", name="emissive_red_led"))
    g.textures.append(Texture(source=len(g.images) - 1, sampler=g.textures[0].sampler))
    m = g.materials[0]
    m.emissiveTexture = TextureInfo(index=len(g.textures) - 1, texCoord=0)
    m.emissiveFactor = [1.0, 1.0, 1.0]
    g.buffers[0].byteLength = pos
    g.set_binary_blob(b"".join(chunks))
    g.save_binary(dst)
    print("saved", dst)


main(sys.argv[1], sys.argv[2])
