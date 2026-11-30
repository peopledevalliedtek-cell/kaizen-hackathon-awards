/* ============================================================
   RobotScene — แสดงโมเดลหุ่นยนต์ 3D จริง (GLB) ด้วย Three.js
   - โหลดเฉพาะเมื่อตั้ง APP_CONFIG.assets.robotGlb (ไม่ตั้ง = ใช้ภาพแยกชั้นแทน ไม่โหลด Three.js และไม่ยิงคำขอใด ๆ)
   - ควบคุม Animation Clips ด้วย AnimationMixer ตามชื่อคลิป (ดู assets/models/README.md)
   - Dispose ทรัพยากร GPU ทุกครั้งที่ปิดหน้า, หยุด render เมื่อแท็บซ่อน
   ============================================================ */
const RobotScene = (() => {
  const MODEL_URL = ((window.APP_CONFIG || {}).assets || {}).robotGlb || "";   // ตั้งใน config.js: assets:{ robotGlb:"assets/models/robot.glb" } เมื่อมีไฟล์โมเดล
  // ชื่อคลิปที่รองรับ (ไม่สนตัวพิมพ์เล็กใหญ่) — คลิปไหนไม่มีจะข้ามให้เอง
  const CLIPS = {
    idle: ["idle", "idle_floating", "floating"],
    blink: ["blink", "eye_blink", "eyeblinking"],
    head: ["head_rotation", "headrotation", "look"],
    arm: ["arm_movement", "armmovement"],
    hand: ["hand_gesture", "handgesture"],
    thumbs: ["thumbs_up", "thumbsup"],
    body: ["body_movement", "bodymovement"],
    lift: ["trophy_lifting", "trophylifting", "trophy_lift"],
    wave: ["welcome_wave", "wave", "welcome"],
    wait: ["wait", "waiting", "thinking", "anticipation"],
    win: ["victory_celebration", "victory", "celebrate"],
    lose: ["disappointed", "sad", "fail"]
  };

  async function exists() {
    try { const r = await fetch(MODEL_URL, { method: "HEAD", cache: "no-cache" }); const t = r.headers.get("content-type") || ""; return r.ok && !/text\/html/i.test(t); }
    catch (e) { return false; }
  }
  function hasWebGL() { try { const c = document.createElement("canvas"); return !!(c.getContext("webgl2") || c.getContext("webgl")); } catch (e) { return false; } }

  /** host = element ที่จะใส่ canvas (กรอบเดียวกับหุ่นยนต์แบบภาพ). คืนค่า controller หรือ null ถ้าใช้ 3D ไม่ได้ */
  async function init(host, opts = {}) {
    if (!MODEL_URL || !hasWebGL() || !(await exists())) return null;
    let THREE, GLTFLoader;
    try {
      if (!document.querySelector("script[data-rs-importmap]")) {
        const im = document.createElement("script"); im.type = "importmap"; im.dataset.rsImportmap = "1";
        im.textContent = JSON.stringify({ imports: { three: new URL("assets/vendor/three/three.module.min.js", location.href).href } });
        document.head.appendChild(im);
      }
      THREE = await import("three");
      ({ GLTFLoader } = await import(new URL("assets/vendor/three/GLTFLoader.js", location.href).href));
    } catch (e) { console.warn("[RobotScene] โหลด Three.js ไม่ได้", e); return null; }

    let gltf;
    try { gltf = await new GLTFLoader().loadAsync(MODEL_URL); }
    catch (e) { console.warn("[RobotScene] โหลด robot.glb ไม่ได้", e); return null; }

    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, powerPreference: "high-performance" });
    renderer.setClearColor(0x000000, 0);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
    const cv = renderer.domElement; cv.className = "r3d"; cv.setAttribute("aria-hidden", "true");
    host.appendChild(cv);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(28, 1, 0.05, 200);
    scene.add(new THREE.HemisphereLight(0xffffff, 0xffd0d6, 1.1));
    const key = new THREE.DirectionalLight(0xffffff, 2.4); key.position.set(2.5, 4, 5); scene.add(key);
    const rim = new THREE.PointLight(0xff1838, 40, 20); rim.position.set(-3, 2, -2.5); scene.add(rim);
    const rim2 = new THREE.PointLight(0xd4af37, 18, 20); rim2.position.set(3, 1, -2); scene.add(rim2);

    const root = new THREE.Group(); scene.add(root);
    const model = gltf.scene; root.add(model);
    // จัดกึ่งกลางและสเกลให้พอดีกรอบ (เท้าชิดล่าง)
    const box = new THREE.Box3().setFromObject(model), size = box.getSize(new THREE.Vector3()), ctr = box.getCenter(new THREE.Vector3());
    model.position.sub(new THREE.Vector3(ctr.x, box.min.y, ctr.z));
    const H = Math.max(size.y, 1e-3); root.scale.setScalar(2 / H);
    camera.position.set(0, 1.05, 6.2); camera.lookAt(0, 1.0, 0);

    // กระดูกหัว (ใช้ตามเมาส์) และ morph target กระพริบตา
    let head = null; const blinkMorphs = [];
    model.traverse((o) => {
      if (!head && o.isBone && /head/i.test(o.name)) head = o;
      if (o.morphTargetDictionary) for (const k in o.morphTargetDictionary) if (/blink/i.test(k)) blinkMorphs.push([o, o.morphTargetDictionary[k]]);
    });

    const mixer = new THREE.AnimationMixer(model), actions = {};
    for (const key2 in CLIPS) {
      const clip = gltf.animations.find((c) => CLIPS[key2].includes(c.name.toLowerCase().replace(/[\s-]/g, "_")));
      if (clip) actions[key2] = mixer.clipAction(clip);
    }
    const once = ["wave", "thumbs", "lift", "win", "lose", "wait"];
    once.forEach((k) => { if (actions[k]) { actions[k].setLoop(k === "wait" ? THREE.LoopRepeat : THREE.LoopOnce, Infinity); actions[k].clampWhenFinished = true; } });
    ["idle", "blink", "head", "arm", "hand", "body"].forEach((k) => { if (actions[k]) actions[k].setLoop(THREE.LoopRepeat, Infinity); });

    let cur = null;
    const play = (k, fade = 0.3) => {
      const a = actions[k]; if (!a) return false;
      if (cur && cur !== a) cur.fadeOut(fade);
      a.reset().setEffectiveWeight(1).fadeIn(fade).play(); cur = a; return true;
    };
    // คลิปพื้นหลังที่เล่นซ้อนตลอด: กระพริบตา/ขยับหัวเบา ๆ
    ["blink", "head", "body"].forEach((k) => { if (actions[k]) actions[k].reset().play(); });
    const backToIdle = () => { if (!play("idle")) cur = null; };
    mixer.addEventListener("finished", (e) => { if (e.action === actions.win) return; backToIdle(); });
    backToIdle();
    if (!opts.reduceMotion) { if (actions.wave) { play("wave"); } else if (actions.thumbs) play("thumbs"); }

    // ขนาด + วนเรนเดอร์
    const fit = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1)); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); };
    fit(); const ro = new ResizeObserver(fit); ro.observe(host);
    const mouse = { x: 0, y: 0 };
    const onMove = (e) => { mouse.x = (e.clientX / innerWidth - 0.5) * 2; mouse.y = (e.clientY / innerHeight - 0.5) * 2; };
    if (!opts.reduceMotion) window.addEventListener("mousemove", onMove);
    const clock = new THREE.Clock(); let raf = 0, dead = false, still = !!opts.reduceMotion;
    const frame = () => {
      if (dead) return;
      if (!host.isConnected) { dispose(); return; }
      raf = requestAnimationFrame(frame);
      if (document.hidden) return;
      const dt = Math.min(clock.getDelta(), 0.05);
      if (!still) mixer.update(dt);
      const t = clock.elapsedTime;
      if (!actions.idle && !still) root.position.y = Math.sin(t * 1.4) * 0.04;      // ไม่มีคลิป idle = ลอยเบา ๆ ด้วยโค้ด
      if (head && !still) { head.rotation.y += (mouse.x * 0.35 - 0.0) * 0.02; head.rotation.x += (mouse.y * 0.18) * 0.02; }
      else if (!head && !still) { root.rotation.y += ((mouse.x * 0.35) - root.rotation.y) * 0.06; }
      renderer.render(scene, camera);
    };
    frame();

    function dispose() {
      if (dead) return; dead = true; cancelAnimationFrame(raf); ro.disconnect(); window.removeEventListener("mousemove", onMove);
      mixer.stopAllAction(); mixer.uncacheRoot(model);
      const tex = new Set();
      model.traverse((o) => { if (o.geometry) o.geometry.dispose(); const ms = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : []; ms.forEach((m) => { for (const k in m) if (m[k] && m[k].isTexture) tex.add(m[k]); m.dispose(); }); });
      tex.forEach((t) => t.dispose());
      renderer.dispose(); try { renderer.forceContextLoss(); } catch (e) {}
      cv.remove();
    }
    return {
      clips: Object.keys(actions),
      /** state: idle | wait | win | lose | wave | thumbs | lift */
      setState(s) {
        if (still) return;
        if (s === "idle") return backToIdle();
        if (!play(s) && s === "win") play("lift");
      },
      dispose
    };
  }
  return { init, MODEL_URL, CLIPS };
})();
