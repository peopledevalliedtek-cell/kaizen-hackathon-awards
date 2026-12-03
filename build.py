import re
s = open('app.src.html', encoding='utf-8').read()
def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:70], s.count(a)); s = s.replace(a, b)

# --- script includes ---
rep('<script>\n/*CALC*/\n</script>', '<script src="config.js"></script>\n<script>\n/*CALC*/\n</script>\n<script>\n/*STORE*/\n</script>')

# --- header: sign-out button ---
rep('<!--SIGNOUT-->', '<button class="pill" id="signout" style="display:none"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 4H5v16h5M15 8l4 4-4 4M19 12H9"/></svg><span>ออกจากระบบ</span></button>')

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
  const SIG = {};
  const same = (k, v) => { let j; try { j = JSON.stringify(v); } catch (e) { return false; } if (SIG[k] === j) return true; SIG[k] = j; return false; };
  const done = (k) => { S.loaded[k] = true; clearTimeout(timer); render(true); };
  Store.subscribe({
    config: (c) => { if (same("config", c)) return; S.config = c; done("config"); },
    projects: (l) => { if (same("projects", l)) return; S.projects = l; done("projects"); },
    results: (r) => { if (same("results", r)) return; S.results = r; render(true); },
    members: (l) => { if (same("members", l)) return; S.members = l; l.forEach((m) => (S.names[m.email] = m.display_name || m.email)); render(true); },
    scores: (next) => { if (same("scores", next)) return; if (S.role === "admin") detectNew(next); S.judges = next; S.myDoc = next[S.uid] || null; render(true); }
  }, S.role);
  render();
}

function showMsg(title, text) {
  $("#tabs").replaceChildren(); $("#rolelbl").textContent = S.email ? "ไม่มีสิทธิ์เข้าใช้งาน" : "ออฟไลน์";
  $("#main").replaceChildren(h("div", { class: "card", style: "max-width:520px;margin:30px auto;text-align:center" }, h("h2", {}, title), h("p", { class: "hint" }, text),
    S.email ? h("button", { class: "btn", onclick: () => Store.signOut() }, "ออกจากระบบ") : null));
}
/*LOGIN_JS*/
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
const PINS = { set: new Set(), shown: {}, loaded: false };
async function loadPins() { try { PINS.set = new Set(await Store.pinStatus()); } catch (e) { PINS.set = new Set(); } PINS.loaded = true; }
const rndPin = () => { for (;;) { const a = new Uint32Array(1); crypto.getRandomValues(a); const p = String(a[0] % 1000000).padStart(6, "0");
  if (!/^(\d)\1{5}$/.test(p) && !"0123456789012345".includes(p) && !"9876543210987654".includes(p)) return p; } };
async function setPinFor(email, pin) {
  if (pin == null) pin = rndPin();
  let ok = false;
  for (let i = 0; i < 6 && !ok; i++) {
    try { await Store.setPin(email, pin); ok = true; }
    catch (e) { if (/ถูกใช้แล้ว/.test(e.message || "") && i < 5 && !arguments[2]) { pin = rndPin(); continue; } toast("ตั้ง PIN ไม่สำเร็จ: " + (e.message || "")); return false; }
  }
  PINS.set.add(email); PINS.shown[email] = pin; return true;
}
function exportPins() {
  const rows = [["ชื่อ", "อีเมล", "PIN"]];
  S.members.filter((m) => m.role === "judge" && PINS.shown[m.email]).forEach((m) => rows.push([m.display_name || "", m.email, PINS.shown[m.email]]));
  if (rows.length === 1) return toast("ยังไม่มี PIN ที่เพิ่งสร้างให้ดาวน์โหลด (PIN เก่าดูย้อนหลังไม่ได้ ให้กด สุ่ม PIN ใหม่)");
  dl("judge_pins.csv", rows);
}
function membersCard() {
  if (!PINS.loaded) { PINS.loaded = true; loadPins().then(() => { if (S.tab === "judges") render(); }); }
  const em = h("input", { type: "text", placeholder: "อีเมลบริษัท (กรรมการเว้นว่างได้ — ใช้ PIN อย่างเดียว)" }), nm = h("input", { type: "text", placeholder: "ชื่อที่แสดง" }), pn = h("input", { type: "text", inputmode: "numeric", maxlength: "6", placeholder: "PIN 6 หลัก (เว้นว่าง = สุ่มให้)" });
  const rl = h("select", { class: "f" }, h("option", { value: "judge" }, "ผู้ให้คะแนน"), h("option", { value: "admin" }, "ผู้ดูแลระบบ"));
  const refresh = () => render();
  const judges = S.members.filter((m) => m.role === "judge");
  const anyShown = judges.some((m) => PINS.shown[m.email]);
  return h("div", { class: "card" }, h("h2", {}, "รายชื่อผู้มีสิทธิ์เข้าระบบ"),
    h("p", { class: "hint" }, "กรรมการเข้าสู่ระบบด้วย PIN 6 หลัก (กรอกช่องเดียว) · ผู้ดูแลเข้าด้วยอีเมล + รหัสผ่าน · PIN เก็บแบบเข้ารหัส ดูย้อนหลังไม่ได้ จึงแสดงให้เห็นเฉพาะตอนที่เพิ่งตั้ง/สุ่ม"),
    h("div", { class: "row", style: "margin-bottom:10px" },
      h("button", { class: "btn primary", onclick: async () => { const todo = judges.filter((m) => !PINS.set.has(m.email)); if (!todo.length) return toast("กรรมการทุกคนมี PIN แล้ว"); for (const m of todo) await setPinFor(m.email); toast("สร้าง PIN ให้ " + todo.length + " คนแล้ว"); refresh(); } }, "🎲 สร้าง PIN ให้ทุกคนที่ยังไม่มี"),
      anyShown ? h("button", { class: "btn", onclick: exportPins }, "⬇ ดาวน์โหลดรายชื่อ + PIN (CSV)") : null),
    h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "อีเมล"), h("th", {}, "ชื่อ"), h("th", {}, "บทบาท"), h("th", {}, "PIN"), h("th", {}, ""))),
      h("tbody", {}, ...S.members.map((m) => {
        const isJ = m.role === "judge", has = PINS.set.has(m.email), shown = PINS.shown[m.email];
        return h("tr", {}, h("td", {}, /@judge\.pin$/.test(m.email) ? h("span", { style: "color:var(--ink2)" }, "– (เข้าด้วย PIN อย่างเดียว)") : m.email), h("td", {}, m.display_name || ""), h("td", {}, isJ ? "ผู้ให้คะแนน" : "ผู้ดูแลระบบ"),
          h("td", {}, !isJ ? "–" : shown ? h("b", { style: "font-size:18px;letter-spacing:.14em;color:var(--s1)" }, shown) : has ? "●●●●●● (ตั้งแล้ว)" : h("span", { style: "color:var(--ink2)" }, "ยังไม่ตั้ง")),
          h("td", { style: "white-space:nowrap" },
            isJ ? h("button", { class: "btn", onclick: async () => { if (await setPinFor(m.email)) refresh(); } }, has ? "สุ่ม PIN ใหม่" : "สุ่ม PIN") : null, " ",
            isJ ? h("button", { class: "btn", onclick: async () => { const v = prompt("กำหนด PIN ตัวเลข 6 หลักให้ " + (m.display_name || m.email)); if (v == null) return; if (await setPinFor(m.email, v.trim(), true)) refresh(); } }, "ตั้งเอง") : null, " ",
            isJ && has ? h("button", { class: "btn danger", onclick: async () => { try { await Store.clearPin(m.email); PINS.set.delete(m.email); delete PINS.shown[m.email]; refresh(); } catch (e) { toast("ลบ PIN ไม่สำเร็จ"); } } }, "ลบ PIN") : null, " ",
            h("button", { class: "btn danger", disabled: m.email === S.email, onclick: async () => { if (confirm("ลบสิทธิ์ของ " + m.email + " ?  (คะแนนที่เคยให้ยังอยู่)")) try { await Store.removeMember(m.email); } catch (e) { toast("ลบไม่สำเร็จ"); } } }, "ลบสิทธิ์")));
      }))),
    h("div", { class: "grid g2", style: "margin-top:12px" }, h("div", {}, h("label", { class: "fl" }, "อีเมล"), em), h("div", {}, h("label", { class: "fl" }, "ชื่อที่แสดง"), nm)),
    h("div", { class: "grid g2" }, h("div", {}, h("label", { class: "fl" }, "บทบาท"), rl), h("div", {}, h("label", { class: "fl" }, "PIN (เฉพาะกรรมการ)"), pn)),
    h("div", { class: "row", style: "margin-top:10px" }, h("button", { class: "btn primary", onclick: async () => {
      const isJ = rl.value === "judge", typed = em.value.trim();
      if (!isJ && !/^\S+@\S+\.\S+$/.test(typed)) return toast("ผู้ดูแลระบบต้องใส่อีเมลให้ถูกต้อง");
      if (isJ && !typed && !nm.value.trim()) return toast("ใส่ชื่อกรรมการ (หรืออีเมล) อย่างน้อยหนึ่งอย่าง");
      if (typed && !/^\S+@\S+\.\S+$/.test(typed)) return toast("รูปแบบอีเมลไม่ถูกต้อง");
      const pv = pn.value.trim(); if (pv && !/^\d{6}$/.test(pv)) return toast("PIN ต้องเป็นตัวเลข 6 หลัก");
      let addr = typed.toLowerCase();
      if (!addr) { const a = new Uint8Array(5); crypto.getRandomValues(a); addr = "j" + Array.from(a, (x) => x.toString(16).padStart(2, "0")).join("") + "@judge.pin"; }
      try { await Store.addMember({ email: addr, role: rl.value, display_name: nm.value.trim() }); em.value = nm.value = pn.value = "";
        if (isJ && await setPinFor(addr, pv || undefined)) toast("เพิ่มแล้ว และตั้ง PIN ให้เรียบร้อย — ดูในตาราง"); else toast("เพิ่มสิทธิ์แล้ว"); refresh(); }
      catch (e) { toast("เพิ่มไม่สำเร็จ: " + (e.message || "")); } } }, "เพิ่มผู้ใช้")));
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
async function clearTrial() {
  const ids = realProjectsNow().map((p) => p.id);
  if (!confirm("ล้างคะแนนทั้งหมดของ " + S.cat + " ปี " + S.year + " ?\nผลงานยังอยู่ แต่คะแนนทุกใบจะถูกลบและกู้คืนไม่ได้")) return;
  try { await Store.clearScores(ids); toast("ล้างคะแนนแล้ว"); } catch (e) { toast("ล้างไม่สำเร็จ: " + (e.message || e)); }
}
function exportRaw() {
  const cat = catDef(), P = projectsNow(), rows = [["กรรมการ", "ผลงาน", "ทีม", ...cat.criteria.map((c) => c.name), "รวม", "หมายเหตุ", "เวลา"]];
  Object.entries(S.judges).forEach(([jid, jd]) => P.forEach((p) => { const e = jd.entries && jd.entries[p.id]; if (!e) return; const t = A.entryTotal(cat.criteria, e.s);
    rows.push([jid, p.title, p.team || "", ...cat.criteria.map((c) => e.s[c.id]), t == null ? "ไม่ครบ" : t, e.note || "", new Date(e.ts).toISOString()]); }));
  dl(S.cat + "_" + S.year + "_raw_scores.csv", rows);
}
'''
rep('\ninit();\n})();', extra + '\ninit();\n})();')

# category labels: DB gives Thai name as `thai`; keep English `label` from defaults (cats() merges)
assert 'S.db' not in s and 'claude.use' not in s, "leftover"
s = s.replace('</style>', open('login/login.css', encoding='utf-8').read() + '\n' + open('theme/theme.css', encoding='utf-8').read() + '</style>', 1)
out = s.replace('/*LOGIN_JS*/', open('login/login.js', encoding='utf-8').read() + '\n' + open('login/robot3d.js', encoding='utf-8').read() + '\n' + open('theme/theme.js', encoding='utf-8').read()).replace('/*CALC*/', open('calc.js', encoding='utf-8').read()).replace('/*STORE*/', open('store.js', encoding='utf-8').read())
open('index.html', 'w', encoding='utf-8').write(out)
print("built", len(out))
