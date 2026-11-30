import re
s = open('app.src.html', encoding='utf-8').read()
def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:70], s.count(a)); s = s.replace(a, b)

# --- script includes ---
rep('<script>\n/*CALC*/\n</script>', '<script src="config.js"></script>\n<script>\n/*CALC*/\n</script>\n<script>\n/*STORE*/\n</script>')

# --- header: sign-out button ---
rep('<span class="role"><i class="live"></i>', '<button class="pill" id="signout" style="display:none">ออกจากระบบ</button>\n    <span class="role"><i class="live"></i>')

# --- init(): replace db/user setup through subscriptions ---
a = s.index('  let db = null, user = null;')
b = s.index('/* realtime "someone just scored" feed (admin) */')
new_init = '''  $("#signout").onclick = () => Store.signOut();
  let st;
  try { st = await Store.init(); } catch (e) { showMsg("เชื่อมต่อระบบไม่ได้", String(e.message || e)); return; }
  if (!st.email) { showLogin(); return; }
  S.uid = st.email; S.role = st.role; S.email = st.email;
  $("#signout").style.display = "";
  if (st.role === "none") { S.role = "none"; showMsg("ไม่มีสิทธิ์เข้าใช้งาน", "บัญชี " + st.email + " ยังไม่อยู่ในรายชื่อผู้มีสิทธิ์ กรุณาติดต่อผู้ดูแลระบบ"); return; }
  S.tab = S.role === "admin" ? "dash" : "score";
  if (Store.mode === "memory") toast("โหมดทดลองในเครื่อง — ยังไม่ได้ต่อฐานข้อมูล (ดู config.js)");

  const timer = setTimeout(() => toast("เชื่อมต่อข้อมูลช้า… กรุณารอสักครู่"), 10000);
  const done = (k) => { S.loaded[k] = true; clearTimeout(timer); render(true); };
  Store.subscribe({
    config: (c) => { S.config = c; done("config"); },
    projects: (l) => { S.projects = l; done("projects"); },
    results: (r) => { S.results = r; render(true); },
    members: (l) => { S.members = l; l.forEach((m) => (S.names[m.email] = m.display_name || m.email)); render(true); },
    scores: (next) => { if (S.role === "admin") detectNew(next); S.judges = next; S.myDoc = next[S.uid] || null; render(true); }
  }, S.role);
  render();
}

function showMsg(title, text) {
  $("#tabs").replaceChildren(); $("#rolelbl").textContent = S.email ? "ไม่มีสิทธิ์เข้าใช้งาน" : "ออฟไลน์";
  $("#main").replaceChildren(h("div", { class: "card", style: "max-width:520px;margin:30px auto;text-align:center" }, h("h2", {}, title), h("p", { class: "hint" }, text),
    S.email ? h("button", { class: "btn", onclick: () => Store.signOut() }, "ออกจากระบบ") : null));
}
function showLogin() {
  document.body.classList.add("loginmode");
  $("#tabs").replaceChildren();
  const reduce = matchMedia("(prefers-reduced-motion:reduce)").matches;
  const mobile = matchMedia("(max-width:860px)").matches;
  const svg = {
    mail: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
    lock: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M17 9h-1V7a4 4 0 0 0-8 0v2H7a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-8a2 2 0 0 0-2-2Zm-7-2a2 2 0 0 1 4 0v2h-4V7Zm2 11a2 2 0 1 1 0-4 2 2 0 0 1 0 4Z"/></svg>',
    eye: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg>',
    eyeoff: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3l18 18M10.6 5.1A10 10 0 0 1 12 5c6.5 0 10 7 10 7a17 17 0 0 1-3.2 4.2M6.6 6.6C3.7 8.4 2 12 2 12s3.5 7 10 7a10 10 0 0 0 4.4-1"/></svg>',
    arrow: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    plane: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 2 11 13M22 2l-7 20-4-9-9-4 20-7Z"/></svg>'
  };
  const ico = (cls, key) => { const e = h("span", { class: cls }); e.innerHTML = svg[key]; return e; };
  const em = h("input", { type: "text", placeholder: "อีเมลผู้ใช้งาน", autocomplete: "username", "aria-label": "อีเมล" });
  const pw = h("input", { type: "password", placeholder: "รหัสผ่าน", autocomplete: "current-password", "aria-label": "รหัสผ่าน" });
  const eye = h("button", { type: "button", class: "eye", "aria-label": "แสดง/ซ่อนรหัสผ่าน" });
  eye.innerHTML = svg.eyeoff;
  eye.onclick = () => { const show = pw.type === "password"; pw.type = show ? "text" : "password"; eye.innerHTML = show ? svg.eye : svg.eyeoff; };
  const msg = h("p", { class: "lmsg", role: "status", "aria-live": "polite" });
  const say = (t, kind) => { msg.className = "lmsg" + (kind ? " " + kind : ""); msg.textContent = t; };
  const okEmail = () => em.value.trim().includes("@") && em.value.trim().includes(".");
  const GO = '<span class="dot">' + svg.arrow + "</span><span>เข้าสู่ระบบ</span>";
  let busy = false;
  const lock = (on) => { busy = on; btn.disabled = on; link.disabled = on; };

  /* ---------- ชั้นภาพ: หุ่นยนต์ / ดวงตา / ถ้วยรางวัล / นีออน ---------- */
  const robot = h("div", { class: "lrbt" }, h("div", { class: "fl" }, h("div", { class: "tl" },
    h("img", { src: "assets/robot.webp", alt: "ALLIED-TEK AI mascot", draggable: "false" }),
    h("img", { class: "eyes", src: "assets/eyes.png", alt: "", draggable: "false" }))));
  const ring = h("div", { class: "lfx lring" });
  ring.innerHTML = '<svg viewBox="0 0 1672 941" width="100%" height="100%" aria-hidden="true"><defs><linearGradient id="lg1" x1="0" x2="1"><stop offset="0" stop-color="#ff1838" stop-opacity="0"/><stop offset=".6" stop-color="#ff1838"/><stop offset="1" stop-color="#fff"/></linearGradient></defs>'
    + '<ellipse class="r1" cx="510" cy="838" rx="350" ry="62"/><ellipse class="r3" cx="510" cy="805" rx="300" ry="50"/><ellipse class="r2" cx="510" cy="770" rx="272" ry="42"/>'
    + '<ellipse class="lpulse" cx="510" cy="838" rx="360" ry="64"/><ellipse class="lpulse" style="animation-delay:1.8s" cx="510" cy="838" rx="360" ry="64"/>'
    + '<path class="c1" pathLength="1000" d="M60 780 C150 500 430 420 900 610"/><path class="c2" pathLength="1000" d="M920 720 C700 560 300 590 110 700"/></svg>';
  const sparks = [[70.2, 30.2, 0], [77.6, 32, 1.1], [45.8, 35.5, 0.6], [27.5, 37, 1.7]].map((q) => h("div", { class: "lspark", style: "left:" + q[0] + "%;top:" + q[1] + "%;animation-delay:" + q[2] + "s" }));
  const trophy = h("div", { class: "ltroph" }, h("img", { src: "assets/trophy.webp", alt: "", draggable: "false" }));
  const cv = h("canvas", { class: "lfx", "aria-hidden": "true" });
  const flash = h("div", { class: "lflash" });

  /* ---------- การ์ดเข้าสู่ระบบ ---------- */
  const btn = h("button", { type: "button", class: "lb go", style: "top:65.9%;height:6.1%" });
  btn.innerHTML = GO;
  const link = h("button", { type: "button", class: "lb alt", style: "top:73.5%;height:5.6%" });
  link.innerHTML = svg.plane + "<span>ส่งลิงก์ทางอีเมลแทน</span>";
  const f1 = h("div", { class: "lf", style: "top:50.8%;height:5.5%" }, ico("ic", "mail"), em);
  const f2 = h("div", { class: "lf", style: "top:58.2%;height:5.7%" }, ico("ic", "lock"), pw, eye);
  const ltop = h("div", { class: "ltop" }, h("img", { src: "assets/trophy.webp", alt: "" }));
  const card = h("div", { class: "lcard", style: mobile ? "" : "display:contents" }, ltop,
    h("h2", { class: "ltitle" }, "เข้าสู่ระบบ"), h("p", { class: "lhint" }, "ระบบสำหรับผู้ดูแลและกรรมการเท่านั้น"), f1, f2, btn, link, msg);
  const stage = h("div", { class: "lstage" }, h("div", { class: "lshadow" }), ring, robot, h("div", { class: "lcbox" }), trophy, ...sparks, card, cv, flash);

  /* ---------- ล็อกอินจริง (Supabase เดิม) ---------- */
  const loginPw = async () => {
    if (busy) return;
    if (!okEmail()) { say("รูปแบบอีเมลไม่ถูกต้อง", "err"); em.focus(); return; }
    if (!pw.value) { say("กรุณากรอกรหัสผ่าน", "err"); pw.focus(); return; }
    lock(true); btn.innerHTML = '<span class="spin"></span><span>กำลังเข้าสู่ระบบ…</span>'; say("");
    try { await Store.signInPassword(em.value, pw.value); celebrate(); }
    catch (e) { say(/invalid login/i.test(e.message || "") ? "อีเมลหรือรหัสผ่านไม่ถูกต้อง" : "เข้าสู่ระบบไม่สำเร็จ: " + (e.message || e), "err"); lock(false); btn.innerHTML = GO; pw.select(); }
  };
  btn.onclick = loginPw;
  pw.addEventListener("keydown", (e) => { if (e.key === "Enter") loginPw(); });
  em.addEventListener("keydown", (e) => { if (e.key === "Enter") pw.focus(); });
  link.onclick = async () => {
    if (busy) return;
    if (!okEmail()) { say("รูปแบบอีเมลไม่ถูกต้อง", "err"); em.focus(); return; }
    lock(true); say("กำลังส่งลิงก์…");
    try { await Store.signIn(em.value); say("ส่งลิงก์ไปที่ " + em.value.trim() + " แล้ว — เปิดอีเมลและกดลิงก์เพื่อเข้าสู่ระบบ", "ok"); }
    catch (e) { say("ส่งลิงก์ไม่สำเร็จ: " + (e.message || e), "err"); }
    lock(false);
  };

  /* ---------- อนุภาค + ฉลองเมื่อสำเร็จ ---------- */
  const ctx = cv.getContext("2d"); let W = 0, H = 0, dpr = 1;
  const fit = () => { dpr = Math.min(2, window.devicePixelRatio || 1); W = cv.width = Math.max(1, cv.clientWidth * dpr); H = cv.height = Math.max(1, cv.clientHeight * dpr); };
  const COL = ["255,24,56", "215,25,53", "212,175,55", "255,255,255", "200,205,211"];
  const amb = Array.from({ length: mobile ? 0 : 38 }, () => ({ x: 0.04 + Math.random() * 0.55, y: Math.random(), r: 0.5 + Math.random() * 1.7, v: 0.00005 + Math.random() * 0.00016, c: Math.random() < 0.55 ? "255,24,56" : "212,175,55", a: 0.3 + Math.random() * 0.5 }));
  let bursts = [];
  const burst = (fx, fy, n) => { for (let i = 0; i < n; i++) { const an = Math.random() * 6.2832, sp = 3 + Math.random() * 9; bursts.push({ x: fx * W, y: fy * H, vx: Math.cos(an) * sp * dpr, vy: (Math.sin(an) * sp - 4) * dpr, g: 0.16 * dpr, s: (3 + Math.random() * 5) * dpr, rot: Math.random() * 6, vr: (Math.random() - 0.5) * 0.4, c: COL[(Math.random() * COL.length) | 0], life: 1 }); } };
  let raf = 0;
  const loop = () => {
    if (!cv.isConnected) return;
    ctx.clearRect(0, 0, W, H);
    for (const p of amb) {
      p.y -= p.v * 16; if (p.y < -0.02) { p.y = 1.02; p.x = 0.04 + Math.random() * 0.55; }
      ctx.beginPath(); ctx.fillStyle = "rgba(" + p.c + "," + p.a + ")"; ctx.shadowBlur = 8 * dpr; ctx.shadowColor = "rgba(" + p.c + ",.9)";
      ctx.arc(p.x * W, p.y * H, p.r * W / 1000, 0, 6.2832); ctx.fill();
    }
    ctx.shadowBlur = 0;
    bursts = bursts.filter((b) => b.life > 0);
    for (const b of bursts) {
      b.vy += b.g; b.x += b.vx; b.y += b.vy; b.rot += b.vr; b.life -= 0.012;
      ctx.save(); ctx.translate(b.x, b.y); ctx.rotate(b.rot); ctx.fillStyle = "rgba(" + b.c + "," + Math.max(0, b.life) + ")"; ctx.fillRect(-b.s / 2, -b.s / 4, b.s, b.s / 2); ctx.restore();
    }
    raf = requestAnimationFrame(loop);
  };
  const celebrate = () => {
    say("เข้าสู่ระบบสำเร็จ — กำลังเข้าสู่ระบบ…", "ok");
    btn.innerHTML = '<span class="dot">' + svg.arrow + "</span><span>สำเร็จ</span>";
    if (reduce) { location.reload(); return; }
    stage.classList.add("win"); robot.classList.add("win");
    burst(0.3, 0.42, 90); setTimeout(() => burst(0.62, 0.38, 70), 350); setTimeout(() => burst(0.45, 0.3, 80), 700);
    setTimeout(() => stage.classList.add("out"), 1700);
    setTimeout(() => location.reload(), 2250);
  };

  /* ---------- Hover: หุ่นยนต์หันตามเมาส์ ---------- */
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
  if (!reduce && !mobile) { fit(); window.addEventListener("resize", fit); loop(); }
  else if (!reduce) { fit(); window.addEventListener("resize", fit); loop(); }
}

'''
s = s[:a] + new_init + s[b:]

# --- save score ---
a = s.index('      const ref = S.db.doc("scores/" + S.uid)')
b = s.index('      toast("บันทึกคะแนนเรียบร้อย ✔")')
s = s[:a] + '      await Store.saveScore(p.id, { s: { ...s }, note: note.slice(0, 500) });\n' + s[b:]

# --- projects ---
rep('await S.db.collection("projects").add({ ...o, year: S.year, type: S.cat, created: Date.now() });', 'await Store.addProject({ ...o, year: S.year, type: S.cat });')
rep('await S.db.doc("projects/" + p.id).delete();', 'await Store.deleteProject(p.id);')

# --- criteria save ---
a = s.index('        try { const r = S.db.doc("config/main");')
b = s.index('\n', a)
s = s[:a] + '        try { await Store.saveCategory(S.cat, { criteria: cat.criteria, returnMax: cat.returnMax }); toast("บันทึกเกณฑ์แล้ว"); } catch (e) { toast("บันทึกไม่สำเร็จ: " + (e.message || "")); } } }, "บันทึกเกณฑ์"))),' + s[b:]
rep('const payload = { categories: { [S.cat]: { criteria: cat.criteria, returnMax: cat.returnMax } } };', '')
# cfgMerge
a = s.index('async function cfgMerge(o)')
b = s.index('\n', a)
s = s[:a] + 'async function cfgMerge(o) { const [k, v] = Object.entries(o.cycles)[0]; const [y, c] = k.split("_"); await Store.setCycle(+y, c, v); }' + s[b:]
# close cycle
rep('await S.db.doc("results/" + cycKey()).set(', 'await Store.saveResult(')

# --- members card + judges tab text ---
rep('m.replaceChildren(h("div", { class: "card" }, h("h2", {}, "กรรมการและความคืบหน้า"),', 'm.replaceChildren(membersCard(), h("div", { class: "card" }, h("h2", {}, "กรรมการและความคืบหน้า"),')
rep('สิทธิ์ถูกกำหนดผ่านปุ่มแชร์ของ Claude: Editor = ผู้ดูแลระบบ · Contributor = ผู้ให้คะแนน · Viewer = ดูอย่างเดียว กรรมการแต่ละคนเห็นเฉพาะคะแนนของตนเอง', 'กรรมการแต่ละคนเห็นเฉพาะคะแนนของตนเอง (บังคับที่ฐานข้อมูลด้วย Row Level Security ไม่ใช่แค่ซ่อนที่หน้าจอ)')
rep('const S = {', 'const S = {\n  members: [], email: null,')

extra = r'''
/* ---------- members (admin) ---------- */
function membersCard() {
  const em = h("input", { type: "text", placeholder: "อีเมลบริษัท" }), nm = h("input", { type: "text", placeholder: "ชื่อที่แสดง" });
  const rl = h("select", { class: "f" }, h("option", { value: "judge" }, "ผู้ให้คะแนน"), h("option", { value: "admin" }, "ผู้ดูแลระบบ"));
  return h("div", { class: "card" }, h("h2", {}, "รายชื่อผู้มีสิทธิ์เข้าระบบ"),
    h("p", { class: "hint" }, "เฉพาะอีเมลในรายชื่อนี้เท่านั้นที่เข้าใช้งานได้ (ล็อกอินด้วยลิงก์ที่ส่งเข้าอีเมล) — ใช้อีเมลตัวพิมพ์เล็กหรือใหญ่ก็ได้"),
    h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "อีเมล"), h("th", {}, "ชื่อ"), h("th", {}, "บทบาท"), h("th", {}, ""))),
      h("tbody", {}, ...S.members.map((m) => h("tr", {}, h("td", {}, m.email), h("td", {}, m.display_name || ""), h("td", {}, m.role === "admin" ? "ผู้ดูแลระบบ" : "ผู้ให้คะแนน"),
        h("td", {}, h("button", { class: "btn danger", disabled: m.email === S.email, onclick: async () => { if (confirm("ลบสิทธิ์ของ " + m.email + " ?  (คะแนนที่เคยให้ยังอยู่)")) try { await Store.removeMember(m.email); } catch (e) { toast("ลบไม่สำเร็จ"); } } }, "ลบ")))))),
    h("div", { class: "grid g2", style: "margin-top:12px" }, h("div", {}, h("label", { class: "fl" }, "อีเมล"), em), h("div", {}, h("label", { class: "fl" }, "ชื่อที่แสดง"), nm)),
    h("label", { class: "fl" }, "บทบาท"), rl,
    h("div", { class: "row", style: "margin-top:10px" }, h("button", { class: "btn primary", onclick: async () => {
      if (!/^\S+@\S+\.\S+$/.test(em.value.trim())) return toast("รูปแบบอีเมลไม่ถูกต้อง");
      try { await Store.addMember({ email: em.value, role: rl.value, display_name: nm.value.trim() }); em.value = nm.value = ""; toast("เพิ่มสิทธิ์แล้ว"); } catch (e) { toast("เพิ่มไม่สำเร็จ: " + (e.message || "")); } } }, "เพิ่มผู้ใช้")));
}

/* ---------- CSV export ---------- */
function dl(name, rows) {
  const esc = (v) => { v = v == null ? "" : String(v); return /[",\n\r]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
  const blob = new Blob(["﻿" + rows.map((r) => r.map(esc).join(",")).join("\r\n")], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
function exportSummary() {
  const cat = catDef(), ag = agg();
  dl(S.cat + "_" + S.year + "_summary.csv", [["อันดับ", "ผลงาน", "ทีม", "แผนก", "จำนวนกรรมการ", "คะแนนเฉลี่ย (เต็ม " + ag.maxTotal + ")", ...cat.criteria.map((c) => c.name + " (เฉลี่ย)"), "สถานะ"],
    ...ag.rows.map((r) => [r.rank || "", r.project.title, r.project.team || "", r.project.dept || "", r.n, fmt(r.cents), ...r.crit.map((c) => fmt(c.cents)), r.status])]);
}
function exportRaw() {
  const cat = catDef(), P = projectsNow(), rows = [["กรรมการ", "ผลงาน", "ทีม", ...cat.criteria.map((c) => c.name), "รวม", "หมายเหตุ", "เวลา"]];
  Object.entries(S.judges).forEach(([jid, jd]) => P.forEach((p) => { const e = jd.entries && jd.entries[p.id]; if (!e) return; const t = A.entryTotal(cat.criteria, e.s);
    rows.push([jid, p.title, p.team || "", ...cat.criteria.map((c) => e.s[c.id]), t == null ? "ไม่ครบ" : t, e.note || "", new Date(e.ts).toISOString()]); }));
  dl(S.cat + "_" + S.year + "_raw_scores.csv", rows);
}
'''
rep('\ninit();\n})();', extra + '\ninit();\n})();')
rep('h("div", { class: "row", style: "margin-bottom:12px" }, h("button", { class: "btn", onclick: startDemo }, "▶ ลองโหมดสาธิต (ข้อมูลจำลอง + แอนิเมชัน)")),',
    'h("div", { class: "row", style: "margin-bottom:12px" }, h("button", { class: "btn", onclick: exportSummary }, "⬇ CSV สรุปผล"), h("button", { class: "btn", onclick: exportRaw }, "⬇ CSV คะแนนรายใบ"), h("button", { class: "btn", style: "color:#c0392b", onclick: async () => { const ids = realProjectsNow().map((p) => p.id); if (!confirm("ล้างคะแนนทั้งหมดของ " + S.cat + " ปี " + S.year + " ?\\nผลงานยังอยู่ แต่คะแนนทุกใบจะถูกลบและกู้คืนไม่ได้")) return; try { await Store.clearScores(ids); toast("ล้างคะแนนแล้ว"); } catch (e) { toast("ล้างไม่สำเร็จ: " + (e.message || e)); } } }, "🗑 ล้างคะแนนทดสอบ")),')

# category labels: DB gives Thai name as `thai`; keep English `label` from defaults (cats() merges)
assert 'S.db' not in s and 'claude.use' not in s, "leftover"
out = s.replace('/*CALC*/', open('calc.js', encoding='utf-8').read()).replace('/*STORE*/', open('store.js', encoding='utf-8').read())
open('index.html', 'w', encoding='utf-8').write(out)
print("built", len(out))
