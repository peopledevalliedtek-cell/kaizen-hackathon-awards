# ALLIED-TEK Robot — Welcome_Wave

ไฟล์ที่เกี่ยวข้อง
- `tools/blender_robot_wave.py` — สคริปต์ Blender สร้าง Rig แขนขวา + Animation `Welcome_Wave` แล้ว Export GLB
- `assets/models/allied-tek-robot-wave.glb` — ผลลัพธ์ (ผ่าน `gltf-transform quantize` เพื่อลดขนาด 19.6 → 13.5 MB)
- `tools/recolor_robot_red.py` — ปรับสีใน Texture เป็นแดง-ขาว-เงิน-ดำ (LED ฟ้า→แดงเรืองแสง, ข้อต่อน้ำเงิน→กราไฟต์) ไฟล์ GLB ปัจจุบันผ่านขั้นนี้แล้ว
- โมเดลต้นฉบับ (ดัดแปลงสีแล้ว — ระบุไว้ในเครดิต): "Friendly Robot" โดย fadzleina (Sketchfab) ลิขสิทธิ์ CC-BY-4.0 — **ต้องใส่เครดิตผู้สร้าง** เมื่อใช้งานจริง
  (https://sketchfab.com/3d-models/friendly-robot-05978e8ee6c84fd296dc8adf5f0a0f7b)

## วิธีรันใน Blender (GUI)
1. เปิด Blender 4.x/5.x → ลบวัตถุเริ่มต้นไม่ต้อง (สคริปต์ล้างฉากเอง)
2. แท็บ **Scripting** → **Open** → เลือก `tools/blender_robot_wave.py`
3. แก้ 2 บรรทัดบนสุดของส่วนตั้งค่า: `INPUT_GLB` (ที่อยู่ friendly_robot.glb) และ `OUTPUT_GLB` (ที่อยู่ไฟล์ผลลัพธ์ เช่น `C:/work/allied-tek-robot-wave.glb`)
4. กด **Run Script** (▶) — ดูผลใน Window > Toggle System Console ต้องเห็น `QC ... ` และ `Export สำเร็จ`

รันแบบ Command line: `blender -b --python tools/blender_robot_wave.py -- --input friendly_robot.glb --output allied-tek-robot-wave.glb`

## วิธีตรวจ Animation ใน Blender
1. เปลี่ยนเป็น Workspace **Animation** → เลือก Armature `AlliedTek_Rig` → กด Space เล่น (ช่วงเฟรม 1–97, 30 fps)
2. เฟรม 1 และ 97 ต้องเป็นท่ากางแขนเหมือนต้นฉบับ; เฟรม ~25–70 แขนขวายกขึ้นและโบก 3 ครั้ง
3. เข้า Pose Mode ดูกระดูก `Root → Shoulder_R → Elbow_R`; ใน Weight Paint ดูน้ำหนักได้ที่ Vertex Groups
4. สคริปต์ตรวจอัตโนมัติให้แล้ว: ท่าเริ่ม/จบต้องตรงต้นฉบับ, ลำตัว/หัว/แขนซ้าย/ขาต้องไม่ขยับ, เปลือกแขนต้องไม่ยืด — ถ้าไม่ผ่านจะไม่ Export

## Export GLB เอง (ถ้าไม่ใช้สคริปต์ส่วนท้าย)
File → Export → glTF 2.0 (.glb) → Format: GLB, ติ๊ก **Animation** และ **Skinning** → Export

## ลดขนาดไฟล์ (ไม่เปลี่ยนรูปทรง ความคลาดเคลื่อน < 0.01%)
`npx @gltf-transform/cli quantize allied-tek-robot-wave.glb allied-tek-robot-wave.min.glb`

## ใช้กับ Three.js
คลิปชื่อ `Welcome_Wave` (3.2 วินาที) — `RobotScene` ของหน้า Login จับชื่อนี้ให้อัตโนมัติ
เปิดใช้โดยใส่ใน `config.js`: `assets: { robotGlb: "assets/models/allied-tek-robot-wave.glb" }`
หมายเหตุ: ท่าพักคือ T-pose กว้าง ~2.0 หน่วย ต้องเว้นความกว้างกรอบหุ่นยนต์ให้พอ
