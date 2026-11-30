"""
ALLIED-TEK Robot Mascot — สร้าง Rig แขนขวา + Animation "Welcome_Wave" จาก friendly_robot.glb
=========================================================================================
รันได้ 2 แบบ
  A) ใน Blender (GUI):  Scripting > Open > Run Script   (แก้ INPUT_GLB / OUTPUT_GLB ด้านล่างก่อน)
  B) Command line:      blender -b --python tools/blender_robot_wave.py -- \
                            --input friendly_robot.glb --output allied-tek-robot-wave.glb
     (หรือ `pip install bpy` แล้วรัน  python3 tools/blender_robot_wave.py --input ... --output ...)

สิ่งที่สคริปต์ทำ (ไม่แก้รูปทรง/สี/วัสดุ/Texture ใด ๆ):
  1. Import GLB ต้นฉบับ และตรวจโครงสร้าง (จำนวน mesh, ขนาด, ท่อแขนขวาเป็นทรงกระบอกสะอาดหรือไม่)
     -- ถ้าโครงสร้างไม่ตรงที่คาด สคริปต์จะ "หยุดและแจ้งปัญหา" ไม่ทำโมเดลผิดรูป
  2. สร้าง Armature 3 กระดูก:  Root (ตัว/หัว/แขนซ้าย/ขา = ไม่ขยับ) -> Shoulder_R -> Elbow_R
  3. ทำ Skin Weight แบบกำหนดตามตำแหน่ง: ตัวหุ่นทั้งหมดผูกกับ Root 100%, แขนขวา (x < -0.335)
     ผูกกับ Shoulder_R/Elbow_R โดยมีช่วงผสมสั้น ๆ เฉพาะบนท่อข้อต่อสีเข้ม (ไม่แตะเปลือกสีขาว)
  4. สร้าง Action ชื่อ "Welcome_Wave" (30 fps, ~3.2 วินาที): ยกแขน -> โบกมือ 3 ครั้ง -> ลดแขนกลับท่าเดิม
  5. QC: ท่าเริ่ม/จบต้องตรงกับโมเดลต้นฉบับ 100%, เปลือกแขนต้องไม่ยืด/บิด (วัดความยาวขอบ) แล้ว Export GLB
"""
import sys, math, argparse
import bpy
import numpy as np
from mathutils import Vector, Quaternion, Matrix

# ---------------- ตั้งค่า (แก้ได้) ----------------
INPUT_GLB = "friendly_robot.glb"
OUTPUT_GLB = "allied-tek-robot-wave.glb"

FPS = 30
# พิกัดข้อต่อ (หน่วยเดียวกับโมเดล, แกน glTF: X ขวา, Y ขึ้น, Z ออกหน้า; แขนขวาของหุ่น = -X)
SHOULDER_PIVOT = (-0.300, 0.245, 0.000)   # จุดหมุนไหล่ (อยู่ในปากเปลือกไหล่)
ELBOW_PIVOT = (-0.455, 0.245, -0.010)     # จุดหมุนศอก (รอยต่อท่อสีเข้ม -> ปลอกแขนสีขาว)
SHOULDER_CUT = -0.335                     # x ต่ำกว่านี้ = ท่อแขน (เริ่มขยับตามไหล่)
SHOULDER_FULL = -0.385                    # x ต่ำกว่านี้ = ขยับเต็ม 100% ตามกระดูกไหล่
ELBOW_START = -0.425                      # เริ่มผสมน้ำหนักไปกระดูกศอก
ELBOW_FULL = -0.445                       # x ต่ำกว่านี้ = ขยับตามศอก 100% (ปลอกแขน + มือ)
ARM_Y_MAX = 0.42                          # แขนอยู่ต่ำกว่าระดับนี้; หูฟังของหัว (x ~ -0.34, y 0.56-0.69) ต้องไม่ขยับตาม

# ท่า Welcome_Wave (องศา; ลบ = ยกขึ้นด้านบน)  มุมวัดจากแนวแขนตอนกางออก
SHOULDER_RAISE = -10.0      # ไหล่ยกเล็กน้อย
FOREARM_BASE = -70.0        # ปลอกแขนชี้ขึ้น เอียงออกนอกตัวเล็กน้อย (กันชนหัว/หูฟัง)
WAVE_AMPLITUDE = 20.0       # แกว่งไป-กลับ ±20°
T_RAISE, T_WAVE, T_LOWER = 0.8, 1.5, 0.9      # วินาที: ยกแขน / โบก (3 รอบ) / ลดแขน
WAVE_CYCLES = 3

ACTION_NAME = "Welcome_Wave"
ARMATURE_NAME = "AlliedTek_Rig"


def log(*a):
    print("[wave]", *a)


def fail(msg):
    raise SystemExit("[wave][ERROR] " + msg)


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    elif argv and argv[0].endswith(".py"):
        argv = argv[1:]
    else:
        argv = []
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=INPUT_GLB)
    ap.add_argument("--output", default=OUTPUT_GLB)
    return ap.parse_args(argv)


# ---------- พิกัด Blender (Z-up) <-> glTF (Y-up) ----------
def to_gltf(p):   # Blender (x,y,z) -> glTF (x, z, -y)
    return np.stack([p[:, 0], p[:, 2], -p[:, 1]], axis=1)


def to_blender(v):  # glTF (x,y,z) -> Blender (x, -z, y)
    return Vector((v[0], -v[2], v[1]))


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------- 1) Import + ตรวจโครงสร้าง ----------
def import_and_inspect(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        fail("ไม่พบ Mesh ในไฟล์")
    pts, counts = [], []
    for o in meshes:
        n = len(o.data.vertices)
        a = np.empty(n * 3, dtype=np.float32)
        o.data.vertices.foreach_get("co", a)
        a = a.reshape(n, 3)
        m = np.array(o.matrix_world, dtype=np.float64)
        w = a @ m[:3, :3].T + m[:3, 3]
        pts.append(to_gltf(w))
        counts.append(n)
    P = np.concatenate(pts)
    log("meshes:", len(meshes), "vertices:", len(P), "bbox min", P.min(0).round(3), "max", P.max(0).round(3))
    size = P.max(0) - P.min(0)
    if not (1.8 < size[0] < 2.2 and 1.8 < size[1] < 2.1):
        fail("ขนาดโมเดลไม่ตรงกับ friendly_robot.glb ต้นฉบับ (ท่า T-pose กว้าง ~2.0, สูง ~1.9)")
    # ท่อข้อต่อแขนขวาต้องเป็นทรงกระบอกบาง ๆ ในช่วง x -0.34..-0.42 และไม่มีส่วนอื่นของตัวปะปน
    band = P[(P[:, 0] < SHOULDER_CUT - 0.005) & (P[:, 0] > ELBOW_START) & (P[:, 1] < ARM_Y_MAX)]
    ear = P[(P[:, 0] < SHOULDER_CUT) & (P[:, 1] >= ARM_Y_MAX)]
    log("จุดหูฟัง/หัวที่ล้ำ x <", SHOULDER_CUT, "(อยู่กับตัว ไม่ขยับ):", len(ear))
    if len(band) < 50:
        fail("ไม่พบท่อแขนขวาในช่วงที่คาด -- ตำแหน่งข้อต่อต่างจากไฟล์ต้นฉบับ")
    r = np.hypot(band[:, 1] - SHOULDER_PIVOT[1], band[:, 2] - 0.0)
    log("ท่อแขนขวา: จุด", len(band), "รัศมี", round(float(r.min()), 3), "-", round(float(r.max()), 3))
    if r.max() > 0.075:
        fail("ช่วงข้อต่อไหล่มีชิ้นส่วนอื่นปนอยู่ (รัศมี > 0.075) -- แยกแขนด้วยระนาบไม่ได้อย่างปลอดภัย "
             "ต้องให้ผู้ปั้นโมเดลแยกชิ้นแขนออกก่อน")
    return meshes, pts


# ---------- 2) Armature ----------
def make_armature():
    bpy.ops.object.select_all(action="DESELECT")
    arm_data = bpy.data.armatures.new(ARMATURE_NAME)
    arm = bpy.data.objects.new(ARMATURE_NAME, arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    sp, ep = to_blender(SHOULDER_PIVOT), to_blender(ELBOW_PIVOT)
    root = eb.new("Root")
    root.head, root.tail = Vector((0, 0, 0)), Vector((0, 0, 0.2))
    sh = eb.new("Shoulder_R")
    sh.head, sh.tail = sp, ep
    sh.parent = root
    el = eb.new("Elbow_R")
    el.head, el.tail = ep, ep + Vector((-0.55, 0, 0))   # ไปทางข้อมือ (-X)
    el.parent = sh
    # ให้แกน local ของกระดูกแขนทั้งสองเหมือนกัน (กันการบิดแกนเวลาหมุน)
    el.roll = 0.0
    sh.roll = 0.0
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm


# ---------- 3) Skin weights ----------
def weights_for(P):
    x = P[:, 0]
    w_arm = np.zeros(len(P))                       # น้ำหนักรวมของแขน (ไหล่+ศอก)
    mask = (x < SHOULDER_CUT) & (P[:, 1] < ARM_Y_MAX)
    w_arm[mask] = np.clip((SHOULDER_CUT - x[mask]) / (SHOULDER_CUT - SHOULDER_FULL), 0, 1)
    w_arm = w_arm * w_arm * (3 - 2 * w_arm)        # smoothstep
    w_el = np.clip((ELBOW_START - x) / (ELBOW_START - ELBOW_FULL), 0, 1)
    w_el = w_el * w_el * (3 - 2 * w_el)
    w_sh = w_arm * (1 - w_el)
    w_el = w_arm * w_el
    w_root = 1 - w_arm
    return w_root, w_sh, w_el


def skin(meshes, pts, arm):
    stats = []
    for o, P in zip(meshes, pts):
        w_root, w_sh, w_el = weights_for(P)
        vgs = {n: o.vertex_groups.new(name=n) for n in ("Root", "Shoulder_R", "Elbow_R")}
        for name, w in (("Root", w_root), ("Shoulder_R", w_sh), ("Elbow_R", w_el)):
            full = np.where(w >= 0.9999)[0]
            if len(full):
                vgs[name].add(full.tolist(), 1.0, "REPLACE")
            part = np.where((w > 1e-4) & (w < 0.9999))[0]
            for i in part:
                vgs[name].add([int(i)], float(w[i]), "REPLACE")
        # ผูกกับ Armature โดยไม่ขยับตำแหน่ง
        mw = o.matrix_world.copy()
        o.parent = arm
        o.matrix_world = mw
        mod = o.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
        mod.use_vertex_groups = True
        stats.append((int((w_root < 1).sum()), int(((w_root < 1) & (w_root > 0)).sum())))
    log("จุดที่ขยับตามแขน (รวม/ช่วงผสม):", [s for s in stats])


# ---------- 4) Animation ----------
def angles_at(t):
    """มุมไหล่/ศอก (องศา) ที่เวลา t วินาที"""
    t_wave0 = T_RAISE
    t_wave1 = T_RAISE + T_WAVE
    t_end = t_wave1 + T_LOWER
    up = smooth(t / T_RAISE) * (1 - smooth((t - t_wave1) / T_LOWER))       # 0 -> 1 -> 0
    fade = smooth((t - t_wave0) / 0.15) * (1 - smooth((t - (t_wave1 - 0.15)) / 0.15))
    sway = WAVE_AMPLITUDE * fade * math.sin(2 * math.pi * WAVE_CYCLES * (t - t_wave0) / T_WAVE)
    sh = SHOULDER_RAISE * up
    # มุมสะสมของปลอกแขนจากแนวนอน = FOREARM_BASE (-70) -> ศอกงอ = FOREARM_BASE - SHOULDER_RAISE
    el = (FOREARM_BASE - SHOULDER_RAISE) * up - sway
    return sh, el, t_end


def build_action(arm):
    arm.animation_data_create()
    act = bpy.data.actions.new(ACTION_NAME)
    arm.animation_data.action = act
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    # แกนหมุน = แกน Z ของ glTF (ชี้ออกหน้าจอ) = -Y ใน Blender ; แปลงเป็นแกน local ของกระดูก
    axis_world = Vector((0, -1, 0))
    pb = {n: arm.pose.bones[n] for n in ("Shoulder_R", "Elbow_R")}
    for p in pb.values():
        p.rotation_mode = "QUATERNION"
    loc_axis = {n: (p.bone.matrix_local.to_3x3().inverted() @ axis_world).normalized() for n, p in pb.items()}
    _, _, t_end = angles_at(0)
    n_frames = int(round(t_end * FPS))
    for f in range(n_frames + 1):
        t = f / FPS
        sh, el, _ = angles_at(t)
        for name, deg in (("Shoulder_R", sh), ("Elbow_R", el)):
            pb[name].rotation_quaternion = Quaternion(loc_axis[name], math.radians(deg))
            pb[name].keyframe_insert("rotation_quaternion", frame=f + 1)
    bpy.ops.object.mode_set(mode="OBJECT")
    # เส้นโค้งแบบ Linear ระหว่างคีย์ถี่ ๆ = ไม่มี overshoot ตอนส่งออก
    for fc in act.fcurves if hasattr(act, "fcurves") else []:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    bpy.context.scene.render.fps = FPS
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, n_frames + 1
    log(f"Action '{ACTION_NAME}': {n_frames + 1} เฟรม @ {FPS} fps = {t_end:.2f} วินาที")
    return act, n_frames


# ---------- 5) QC ----------
def eval_world(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in meshes:
        e = o.evaluated_get(dg)
        n = len(e.data.vertices)
        a = np.empty(n * 3, dtype=np.float32)
        e.data.vertices.foreach_get("co", a)
        a = a.reshape(n, 3)
        m = np.array(e.matrix_world, dtype=np.float64)
        out.append(to_gltf(a @ m[:3, :3].T + m[:3, 3]))
    return out


def qc(meshes, pts, n_frames):
    sc = bpy.context.scene
    sc.frame_set(1)
    rest = eval_world(meshes)
    d0 = max(float(np.abs(a - b).max()) for a, b in zip(rest, pts))
    sc.frame_set(n_frames + 1)
    end = eval_world(meshes)
    d1 = max(float(np.abs(a - b).max()) for a, b in zip(end, pts))
    log(f"QC ท่าเริ่ม  ต่างจากต้นฉบับสูงสุด {d0:.2e}   |   ท่าจบ ต่างจากต้นฉบับสูงสุด {d1:.2e}  (ต้อง ~0)")
    if d0 > 1e-4 or d1 > 1e-4:
        fail("ท่าเริ่ม/จบไม่ตรงกับโมเดลต้นฉบับ")
    # ท่ายกสูงสุด: วัดความยืดของขอบ (ต้อง ~1 บนเปลือกแขน, ยอมให้เปลี่ยนเฉพาะช่วงผสมบนท่อ)
    f_peak = int(round((T_RAISE + 0.5 * T_WAVE) * FPS)) + 1
    sc.frame_set(f_peak)
    pose = eval_world(meshes)
    worst_shell, worst_tube, moved_body = 1.0, 1.0, 0.0
    for o, P, Q in zip(meshes, pts, pose):
        n = len(P)
        tri = np.empty(len(o.data.loops) // 1, dtype=np.int32)
        # ใช้ขอบจากรายการ edges ของ mesh
        ed = np.empty(len(o.data.edges) * 2, dtype=np.int32)
        o.data.edges.foreach_get("vertices", ed)
        ed = ed.reshape(-1, 2)
        l0 = np.linalg.norm(P[ed[:, 0]] - P[ed[:, 1]], axis=1)
        l1 = np.linalg.norm(Q[ed[:, 0]] - Q[ed[:, 1]], axis=1)
        ok = l0 > 1e-6
        ratio = np.where(ok, l1 / np.where(ok, l0, 1), 1)
        xa, xb = P[ed[:, 0], 0], P[ed[:, 1], 0]
        ya, yb = P[ed[:, 0], 1], P[ed[:, 1], 1]
        blend = (np.minimum(xa, xb) < SHOULDER_CUT) & (np.maximum(xa, xb) > ELBOW_FULL) & (np.maximum(ya, yb) < ARM_Y_MAX)  # ขอบที่คร่อมช่วงผสมท่อ
        shell = ~blend
        worst_shell = max(worst_shell, float(np.abs(ratio[shell] - 1).max()) + 1) if shell.any() else worst_shell
        worst_tube = max(worst_tube, float(ratio[blend].max())) if blend.any() else worst_tube
        body = (P[:, 0] >= SHOULDER_CUT) | (P[:, 1] >= ARM_Y_MAX)
        moved_body = max(moved_body, float(np.abs(Q[body] - P[body]).max()))
    log(f"QC ท่าโบกมือ: ขอบบนเปลือก/มือ/ลำตัว ยืดสูงสุด ×{worst_shell:.5f} (ต้อง ~1.0) | ท่อข้อต่อยืดสูงสุด ×{worst_tube:.3f} | "
        f"ลำตัว/หัว/แขนซ้าย/ขา ขยับสูงสุด {moved_body:.2e} (ต้อง 0)")
    if worst_shell > 1.002 or moved_body > 1e-6:
        fail("เปลือกแขนหรือลำตัวเกิดการบิดเบี้ยว -- ไม่ export")
    ys = pose[0][:, 1]
    return d0, d1


def export(path):
    bpy.ops.object.select_all(action="SELECT")
    kw = dict(filepath=path, export_format="GLB", export_animations=True, export_skins=True,
              export_yup=True, export_apply=False)
    for extra in ({"export_animation_mode": "ACTIONS"}, {"export_force_sampling": True}, {"export_frame_step": 1}):
        kw.update(extra)
    try:
        bpy.ops.export_scene.gltf(**kw)
    except TypeError:
        # Blender เวอร์ชันที่ไม่รู้จักบางพารามิเตอร์
        for k in ("export_animation_mode", "export_force_sampling", "export_frame_step"):
            kw.pop(k, None)
        bpy.ops.export_scene.gltf(**kw)
    log("Export สำเร็จ ->", path)


def main():
    args = parse_args()
    meshes, pts = import_and_inspect(args.input)
    arm = make_armature()
    skin(meshes, pts, arm)
    act, n_frames = build_action(arm)
    qc(meshes, pts, n_frames)
    bpy.context.scene.frame_set(1)
    export(args.output)


main()
