/* ============================================================
   หน้าเข้าสู่ระบบ ALLIED-TEK — แยกเป็นส่วน ๆ ตามหน้าที่
   CorporateLogo · TitleBlock · InfoPills · RobotMascot(+RobotScene 3D) · Trophy · NeonEffects ·
   ParticleEffects · LoginCard · Loading/Success/Error
   ทุกข้อความแก้ได้ที่ CONTENT หรือ window.APP_CONFIG.loginText (config.js) โดยไม่ต้องแก้ภาพ
   ============================================================ */
const LOGIN_CONTENT = Object.assign({
  title1: "KAIZEN & HACKATHON", title2: "AWARDS", tagline: "Innovate Today for a Better Tomorrow",
  heading: "เข้าสู่ระบบ", hint: "ระบบสำหรับผู้ดูแลและกรรมการเท่านั้น",
  emailPh: "อีเมลผู้ใช้งาน", passPh: "รหัสผ่าน", pinPh: "PIN 6 หลัก", loginBtn: "เข้าสู่ระบบ", linkBtn: "ส่งลิงก์ทางอีเมลแทน", swapAdmin: "ผู้ดูแลระบบ? เข้าด้วยอีเมล", swapPin: "กรรมการ? เข้าด้วย PIN",
  brand: "ALLIED-TEK", brandSub: ["GR", "W TOGETHER"],
  pills: [["bulb", "Continuous", "Improvement"], ["users", "Creative", "Innovation"], ["hand", "Together", "Stronger"]]
}, (window.APP_CONFIG && window.APP_CONFIG.loginText) || {});
/* เปิด/ปิดเอฟเฟกต์แยกอิสระ: window.APP_CONFIG.fx = { particles:false, ring:false, ... } */
const LOGIN_FX = Object.assign({ ring: 1, trails: 1, pulse: 1, sweep: 1, particles: 1, sparkles: 1, trophyShine: 1, platformGlow: 1, shadow: 1, robot3d: 1 }, (window.APP_CONFIG && window.APP_CONFIG.fx) || {});
const LOGIN_ICONS = {
  mail: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
  lock: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M17 9h-1V7a4 4 0 0 0-8 0v2H7a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-8a2 2 0 0 0-2-2Zm-7-2a2 2 0 0 1 4 0v2h-4V7Zm2 11a2 2 0 1 1 0-4 2 2 0 0 1 0 4Z"/></svg>',
  eye: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg>',
  eyeoff: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3l18 18M10.6 5.1A10 10 0 0 1 12 5c6.5 0 10 7 10 7a17 17 0 0 1-3.2 4.2M6.6 6.6C3.7 8.4 2 12 2 12s3.5 7 10 7a10 10 0 0 0 4.4-1"/></svg>',
  arrow: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
  plane: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 2 11 13M22 2l-7 20-4-9-9-4 20-7Z"/></svg>',
  bulb: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6M10 22h4"/></svg>',
  users: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
  hand: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m11 17 2 2a1 1 0 1 0 3-3"/><path d="m14 14 2.5 2.5a1 1 0 1 0 3-3l-3.88-3.88a3 3 0 0 0-4.24 0l-.88.88a1 1 0 1 1-3-3l2.81-2.81a5.79 5.79 0 0 1 7.06-.87l.47.28a2 2 0 0 0 1.42.25L21 4"/><path d="m21 3 1 11h-2M3 3 2 14l6.5 6.5a1 1 0 1 0 3-3M3 4h8"/></svg>'
};
/* สัญลักษณ์ A ของ ALLIED-TEK (SVG ที่วาดตามโลโก้ — ใช้แทนชั่วคราวจนกว่าจะวางไฟล์ต้นฉบับที่ assets/logos/allied-tek.svg) */
const LOGO_MARK = '<svg viewBox="40 45 640 560" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><g stroke-linejoin="round" stroke-width="14">'
  + '<polygon points="215,55 500,55 415,230 300,230" fill="#BF0F1E" stroke="#BF0F1E"/><polygon points="215,55 300,230 245,325 45,325" fill="#E8141F" stroke="#E8141F"/>'
  + '<polygon points="500,55 670,325 470,325 415,230" fill="#E8141F" stroke="#E8141F"/><polygon points="45,325 245,325 140,490" fill="#B40D1B" stroke="#B40D1B"/>'
  + '<polygon points="470,325 670,325 575,490" fill="#B40D1B" stroke="#B40D1B"/><polygon points="358,322 414,408 302,408" fill="#D4121F" stroke="#D4121F"/>'
  + '<polygon points="255,495 468,495 508,572 212,572" fill="#D4121F" stroke="#D4121F"/></g></svg>';

function showLogin() {
  document.body.classList.add("loginmode");
  $("#tabs").replaceChildren();
  const T = LOGIN_CONTENT, FX = LOGIN_FX;
  const reduce = matchMedia("(prefers-reduced-motion:reduce)").matches;
  const mobile = matchMedia("(max-width:860px)").matches;
  const ico = (cls, key) => { const e = h("span", { class: cls }); e.innerHTML = LOGIN_ICONS[key]; return e; };
  const html = (tag, cls, inner, attrs) => { const e = h(tag, Object.assign({ class: cls }, attrs || {})); e.innerHTML = inner; return e; };

  /* ---------- CorporateLogo ---------- */
  const logo = h("div", { class: "llogo" });
  logo.innerHTML = '<div class="lmark">' + LOGO_MARK + '</div><i class="ldiv"></i><div class="lword"><b>' + T.brand + '</b><small>' + T.brandSub[0]
    + '<svg class="leaf" viewBox="0 0 24 24"><path d="M3 21C3 11 9 4 21 3c0 11-6 17-14 17-1.5 0-2.7-.2-4 1Z" fill="#299B50"/></svg>' + T.brandSub[1] + '</small></div>';
  const LOGO_SVG = ((window.APP_CONFIG || {}).assets || {}).logoSvg;                   // ตั้งใน config.js: assets:{ logoSvg:"assets/logos/allied-tek.svg" } เมื่อมีไฟล์โลโก้ต้นฉบับ
  if (LOGO_SVG) logo.replaceChildren(h("img", { src: LOGO_SVG, alt: T.brand, draggable: "false" }));

  /* ---------- TitleBlock (HTML text จริง) ---------- */
  const title = html("div", "ltitleblk", '<svg class="sw" viewBox="0 0 760 250" aria-hidden="true"><defs><linearGradient id="lsw" x1="0" x2="1"><stop offset="0" stop-color="#8E1025"/><stop offset=".45" stop-color="#FF1838"/><stop offset="1" stop-color="#D71935"/></linearGradient></defs>'
    + '<ellipse class="sw1" cx="385" cy="112" rx="352" ry="50" transform="rotate(-8 385 112)" pathLength="1000"/><ellipse class="sw2" cx="385" cy="112" rx="352" ry="50" transform="rotate(-8 385 112)" pathLength="1000"/></svg>'
    + '<div class="t1">' + T.title1 + '</div><div class="t2">' + T.title2 + '</div><div class="t3">' + T.tagline + '</div>');

  /* ---------- InfoPills ---------- */
  const pills = h("div", { class: "lpills" }, ...T.pills.map((p) => html("div", "pl", '<span class="pi">' + LOGIN_ICONS[p[0]] + "</span><span class=\"pt\">" + p[1] + "<br>" + p[2] + "</span>")));

  /* ---------- RobotMascot (ภาพแยกชั้น = fallback) + RobotScene (GLB) ---------- */
  const robot = h("div", { class: "lrbt" }, h("div", { class: "fl" }, h("div", { class: "tl" },
    h("img", { class: "arm", src: "assets/arm.webp", alt: "", draggable: "false" }),
    h("img", { class: "rimg", src: "assets/robot.webp", alt: "ALLIED-TEK AI mascot", draggable: "false" }),
    h("div", { class: "hd" },
      h("img", { class: "head", src: "assets/head.webp", alt: "", draggable: "false" }),
      h("img", { class: "eyes", src: "assets/eyes.webp", alt: "", draggable: "false" })))));
  let ctrl3d = null;                                                                      // controller ของโมเดล 3D (ถ้ามี)
  const pose = (cls, ms) => { robot.classList.add(cls); if (ms) setTimeout(() => robot.classList.remove(cls), ms); };

  /* ---------- NeonEffects (แต่ละตัวเปิด/ปิดแยกได้) ---------- */
  const fx = [];
  if (FX.shadow) fx.push(h("div", { class: "lshadow" }));
  if (FX.platformGlow) fx.push(h("div", { class: "lplat" }));
  const ring = h("div", { class: "lfx lring" });
  ring.innerHTML = '<svg viewBox="0 0 1672 941" width="100%" height="100%" aria-hidden="true"><defs><linearGradient id="lg1" x1="0" x2="1"><stop offset="0" stop-color="#ff1838" stop-opacity="0"/><stop offset=".6" stop-color="#ff1838"/><stop offset="1" stop-color="#fff"/></linearGradient></defs>'
    + (FX.ring ? '<ellipse class="r1" cx="510" cy="838" rx="350" ry="62"/><ellipse class="r3" cx="510" cy="805" rx="300" ry="50"/><ellipse class="r2" cx="510" cy="770" rx="272" ry="42"/>' : "")
    + (FX.pulse ? '<ellipse class="lpulse" cx="510" cy="838" rx="360" ry="64"/><ellipse class="lpulse" style="animation-delay:1.8s" cx="510" cy="838" rx="360" ry="64"/>' : "")
    + (FX.trails ? '<path class="c1" pathLength="1000" d="M60 780 C150 500 430 420 900 610"/><path class="c2" pathLength="1000" d="M920 720 C700 560 300 590 110 700"/>' : "") + "</svg>";
  const sparks = FX.sparkles ? [[70.2, 30.2, 0], [77.6, 32, 1.1], [45.8, 35.5, 0.6], [27.5, 37, 1.7]].map((q) => h("div", { class: "lspark", style: "left:" + q[0] + "%;top:" + q[1] + "%;animation-delay:" + q[2] + "s" })) : [];
  const trophy = h("div", { class: "ltroph" + (FX.trophyShine ? " shine" : "") }, h("img", { src: "assets/trophy.webp", alt: "", draggable: "false" }));
  const cv = h("canvas", { class: "lfx", "aria-hidden": "true" });
  const flash = h("div", { class: "lflash" });

  /* ---------- LoginCard ---------- */
  const em = h("input", { type: "text", placeholder: T.emailPh, autocomplete: "username", "aria-label": "อีเมล" });
  const pw = h("input", { type: "password", placeholder: T.pinPh, autocomplete: "one-time-code", "aria-label": "PIN", inputmode: "numeric", maxlength: "6" });
  const eye = html("button", "eye", LOGIN_ICONS.eyeoff, { type: "button", "aria-label": "แสดง/ซ่อนรหัสผ่าน" });
  eye.onclick = () => { const show = pw.type === "password"; pw.type = show ? "text" : "password"; eye.innerHTML = show ? LOGIN_ICONS.eye : LOGIN_ICONS.eyeoff; };
  const msg = h("p", { class: "lmsg", role: "status", "aria-live": "polite" });
  const say = (t, kind) => { msg.className = "lmsg" + (kind ? " " + kind : ""); msg.textContent = t; };
  const okEmail = () => em.value.trim().includes("@") && em.value.trim().includes(".");
  const GO = '<span class="dot">' + LOGIN_ICONS.arrow + "</span><span>" + T.loginBtn + "</span>";
  let busy = false;
  const btn = html("button", "lb go", GO, { type: "button", style: "top:65.9%;height:6.1%" });
  const link = html("button", "lb alt", LOGIN_ICONS.plane + "<span>" + T.linkBtn + "</span>", { type: "button", style: "top:73.5%;height:5.6%" });
  const swap = html("button", "lswap", "", { type: "button" });
  const lock = (on) => { busy = on; btn.disabled = on; link.disabled = on; swap.disabled = on; };
  const f1 = h("div", { class: "lf", style: "top:50.8%;height:5.5%" }, ico("ic", "mail"), em);
  const f2 = h("div", { class: "lf", style: "top:58.2%;height:5.7%" }, ico("ic", "lock"), pw, eye);
  /* โหมดเข้าสู่ระบบ: pin = กรอก PIN ช่องเดียว (กรรมการ) · admin = อีเมล + รหัสผ่าน (ผู้ดูแล) */
  let mode = "pin";
  const at = (el, top, h2) => { el.style.top = top + "%"; if (h2) el.style.height = h2 + "%"; };
  const setMode = (m) => {
    mode = m; const pinMode = m === "pin";
    f1.style.display = link.style.display = pinMode ? "none" : "";
    pw.placeholder = pinMode ? T.pinPh : T.passPh; pw.maxLength = pinMode ? 6 : 128; pw.inputMode = pinMode ? "numeric" : "text";
    pw.autocomplete = pinMode ? "one-time-code" : "current-password"; pw.setAttribute("aria-label", pinMode ? "PIN" : "รหัสผ่าน"); pw.value = "";
    if (pinMode) { at(f2, 52.5, 6.2); at(btn, 60.8, 6.3); at(swap, 69.2, 4); at(msg, 74.6); }
    else { at(f1, 49.4, 5.3); at(f2, 55.6, 5.5); at(btn, 62, 5.8); at(link, 68.5, 5.2); at(swap, 75.2, 3.4); at(msg, 79.6); }
    swap.textContent = pinMode ? T.swapAdmin : T.swapPin; say("");
  };
  swap.onclick = () => { if (!busy) { setMode(mode === "pin" ? "admin" : "pin"); (mode === "pin" ? pw : em).focus(); } };
  const ltop = h("div", { class: "ltop" }, h("img", { src: "assets/trophy.webp", alt: "" }));
  const card = h("div", { class: "lcard", style: mobile ? "" : "display:contents" }, ltop,
    h("h2", { class: "ltitle" }, T.heading), h("p", { class: "lhint" }, T.hint), f1, f2, btn, link, swap, msg);
  const stage = h("div", { class: "lstage" }, ...fx, ring, logo, title, pills, robot, h("div", { class: "lcbox" }), trophy, ...sparks, card, cv, flash);

  /* ---------- ล็อกอินจริง (Supabase เดิม ไม่เปลี่ยน) ---------- */
  const loginPw = async () => {
    if (busy) return;
    if (mode === "admin" && !okEmail()) { say("รูปแบบอีเมลไม่ถูกต้อง", "err"); em.focus(); return; }
    if (mode === "pin" && !/^[0-9]{6}$/.test(pw.value)) { say("กรุณากรอก PIN ตัวเลข 6 หลัก", "err"); pw.focus(); return; }
    if (!pw.value) { say("กรุณากรอกรหัสผ่าน", "err"); pw.focus(); return; }
    lock(true); btn.innerHTML = '<span class="spin"></span><span>กำลังเข้าสู่ระบบ…</span>'; say("");
    pose("wait"); ctrl3d && ctrl3d.setState("wait");                                        // หุ่นยนต์ท่าทางลุ้น
    try { await (mode === "pin" ? Store.signInPin(pw.value) : Store.signInPassword(em.value, pw.value)); robot.classList.remove("wait"); celebrate(); }
    catch (e) {
      robot.classList.remove("wait"); fail();
      say(/invalid login/i.test(e.message || "") ? "อีเมลหรือรหัสผ่านไม่ถูกต้อง" : (e.message || "เข้าสู่ระบบไม่สำเร็จ"), "err");
      lock(false); btn.innerHTML = GO; pw.select();
    }
  };
  btn.onclick = loginPw;
  pw.addEventListener("keydown", (e) => { if (e.key === "Enter") loginPw(); });
  pw.addEventListener("input", () => { if (mode === "pin") { pw.value = pw.value.replace(/\D/g, "").slice(0, 6); if (pw.value.length === 6) loginPw(); } });
  setMode("pin");
  em.addEventListener("keydown", (e) => { if (e.key === "Enter") pw.focus(); });
  link.onclick = async () => {
    if (busy) return;
    if (!okEmail()) { say("รูปแบบอีเมลไม่ถูกต้อง", "err"); em.focus(); return; }
    lock(true); say("กำลังส่งลิงก์…");
    try { await Store.signIn(em.value); say("ส่งลิงก์ไปที่ " + em.value.trim() + " แล้ว — เปิดอีเมลและกดลิงก์เพื่อเข้าสู่ระบบ", "ok"); }
    catch (e) { say("ส่งลิงก์ไม่สำเร็จ: " + (e.message || e), "err"); }
    lock(false);
  };

  /* ---------- ParticleEffects + Success/Error ---------- */
  const ctx = cv.getContext("2d"); let W = 0, H = 0, dpr = 1;
  const fit = () => { dpr = Math.min(2, window.devicePixelRatio || 1); W = cv.width = Math.max(1, cv.clientWidth * dpr); H = cv.height = Math.max(1, cv.clientHeight * dpr); };
  const COL = ["255,24,56", "215,25,53", "212,175,55", "255,255,255", "200,205,211"];
  const amb = Array.from({ length: FX.particles && !mobile ? 34 : 0 }, () => ({ x: 0.04 + Math.random() * 0.55, y: Math.random(), r: 0.5 + Math.random() * 1.7, v: 0.00005 + Math.random() * 0.00016, c: Math.random() < 0.55 ? "255,24,56" : "212,175,55", a: 0.3 + Math.random() * 0.5 }));
  let bursts = [];
  const burst = (fx0, fy0, n) => { for (let i = 0; i < n; i++) { const an = Math.random() * 6.2832, sp = 3 + Math.random() * 9; bursts.push({ x: fx0 * W, y: fy0 * H, vx: Math.cos(an) * sp * dpr, vy: (Math.sin(an) * sp - 4) * dpr, g: 0.16 * dpr, s: (3 + Math.random() * 5) * dpr, rot: Math.random() * 6, vr: (Math.random() - 0.5) * 0.4, c: COL[(Math.random() * COL.length) | 0], life: 1 }); } };
  const loop = () => {
    if (!cv.isConnected) return;
    requestAnimationFrame(loop);
    if (document.hidden) return;
    ctx.clearRect(0, 0, W, H);
    for (const p of amb) {
      p.y -= p.v * 16; if (p.y < -0.02) { p.y = 1.02; p.x = 0.04 + Math.random() * 0.55; }
      ctx.beginPath(); ctx.fillStyle = "rgba(" + p.c + "," + p.a + ")"; ctx.shadowBlur = 8 * dpr; ctx.shadowColor = "rgba(" + p.c + ",.9)";
      ctx.arc(p.x * W, p.y * H, p.r * W / 1000, 0, 6.2832); ctx.fill();
    }
    ctx.shadowBlur = 0;
    bursts = bursts.filter((b) => b.life > 0);
    for (const b of bursts) { b.vy += b.g; b.x += b.vx; b.y += b.vy; b.rot += b.vr; b.life -= 0.012; ctx.save(); ctx.translate(b.x, b.y); ctx.rotate(b.rot); ctx.fillStyle = "rgba(" + b.c + "," + Math.max(0, b.life) + ")"; ctx.fillRect(-b.s / 2, -b.s / 4, b.s, b.s / 2); ctx.restore(); }
  };
  const celebrate = () => {                                                              // สำเร็จ: กระโดด + ชูถ้วย + confetti + แสงแดง/ทอง
    say("เข้าสู่ระบบสำเร็จ — กำลังเข้าสู่ระบบ…", "ok");
    btn.innerHTML = '<span class="dot">' + LOGIN_ICONS.arrow + "</span><span>สำเร็จ</span>";
    ctrl3d && ctrl3d.setState("win");
    if (reduce) { location.reload(); return; }
    stage.classList.add("win"); robot.classList.add("win");
    burst(0.3, 0.42, 90); setTimeout(() => burst(0.62, 0.38, 70), 350); setTimeout(() => burst(0.45, 0.3, 80), 700);
    setTimeout(() => stage.classList.add("out"), 1700);
    setTimeout(() => location.reload(), 2250);
  };
  const fail = () => { pose("sad", 1700); ctrl3d && ctrl3d.setState("lose"); setTimeout(() => ctrl3d && ctrl3d.setState("idle"), 1800); };   // ไม่สำเร็จ: ผิดหวังเล็กน้อย แล้วให้ลองใหม่

  /* ---------- Hover: หุ่นยนต์หันตามเมาส์ (แบบภาพแยกชั้น) ---------- */
  if (!reduce && !mobile) {
    stage.addEventListener("mousemove", (e) => {
      const r = stage.getBoundingClientRect(), nx = ((e.clientX - r.left) / r.width - 0.5) * 2, ny = ((e.clientY - r.top) / r.height - 0.5) * 2;
      const tl = robot.querySelector(".tl"), ey = robot.querySelector(".eyes");
      tl.style.setProperty("--ry", (nx * 6).toFixed(2) + "deg"); tl.style.setProperty("--rx", (-ny * 3).toFixed(2) + "deg");
      const k = r.width / 1672; ey.style.setProperty("--ex", (nx * 5 * k).toFixed(1) + "px"); ey.style.setProperty("--ey", (ny * 3 * k).toFixed(1) + "px");
    });
    stage.addEventListener("mouseleave", () => { const tl = robot.querySelector(".tl"); tl.style.setProperty("--ry", "0deg"); tl.style.setProperty("--rx", "0deg"); });
  }

  $("#main").replaceChildren(stage);
  $("#rolelbl").textContent = "ยังไม่ได้เข้าสู่ระบบ";
  if (!reduce) { fit(); window.addEventListener("resize", fit); loop(); }
  /* โมเดล 3D จริง: มีไฟล์ assets/models/robot.glb → แทนภาพแยกชั้นให้อัตโนมัติ (ไม่มี/โหลดไม่ได้ = ใช้ภาพแยกชั้นต่อ) */
  if (FX.robot3d) RobotScene.init(robot, { reduceMotion: reduce }).then((c) => { if (c) { ctrl3d = c; robot.classList.add("is3d"); const cr = document.createElement("a"); cr.className = "lcredit"; cr.href = "https://sketchfab.com/3d-models/friendly-robot-05978e8ee6c84fd296dc8adf5f0a0f7b"; cr.target = "_blank"; cr.rel = "noopener"; cr.textContent = "3D model: Friendly Robot by fadzleina (CC BY 4.0), recolored"; robot.closest(".lstage").appendChild(cr); } }).catch(() => {});
}
