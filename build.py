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
  $("#tabs").replaceChildren();
  const em = h("input", { type: "text", placeholder: "อีเมลบริษัท เช่น name@company.com", autocomplete: "username" });
  const pw = h("input", { type: "password", placeholder: "รหัสผ่าน", autocomplete: "current-password", style: "margin-top:8px" });
  const msg = h("p", { class: "hint" }, "ระบบสำหรับผู้ดูแลและกรรมการเท่านั้น — กรอกอีเมลและรหัสผ่าน หรือกดส่งลิงก์เข้าสู่ระบบทางอีเมล");
  const okEmail = () => /^\\S+@\\S+\\.\\S+$/.test(em.value.trim());
  const loginPw = async () => {
    if (!okEmail()) { msg.textContent = "รูปแบบอีเมลไม่ถูกต้อง"; return; }
    if (!pw.value) { msg.textContent = "กรุณากรอกรหัสผ่าน"; return; }
    btn.disabled = true; msg.textContent = "กำลังเข้าสู่ระบบ…";
    try { await Store.signInPassword(em.value, pw.value); location.reload(); }
    catch (e) { msg.textContent = /invalid login/i.test(e.message || "") ? "อีเมลหรือรหัสผ่านไม่ถูกต้อง" : "เข้าสู่ระบบไม่สำเร็จ: " + (e.message || e); btn.disabled = false; }
  };
  pw.addEventListener("keydown", e => { if (e.key === "Enter") loginPw(); });
  const btn = h("button", { class: "btn primary", onclick: loginPw }, "เข้าสู่ระบบ");
  const link = h("button", { class: "btn", onclick: async () => {
    if (!okEmail()) { msg.textContent = "รูปแบบอีเมลไม่ถูกต้อง"; return; }
    link.disabled = true; msg.textContent = "กำลังส่งลิงก์…";
    try { await Store.signIn(em.value); msg.textContent = "ส่งลิงก์ไปที่ " + em.value.trim() + " แล้ว — เปิดอีเมลและกดลิงก์เพื่อเข้าสู่ระบบ (ตรวจโฟลเดอร์สแปมด้วย)"; }
    catch (e) { msg.textContent = "ส่งลิงก์ไม่สำเร็จ: " + (e.message || e); link.disabled = false; }
  } }, "ส่งลิงก์ทางอีเมลแทน");
  $("#main").replaceChildren(h("div", { class: "card", style: "max-width:460px;margin:30px auto" }, h("h2", {}, "เข้าสู่ระบบ"), msg, em, pw, h("div", { style: "margin-top:12px;display:flex;gap:8px;flex-wrap:wrap" }, btn, link)));
  $("#rolelbl").textContent = "ยังไม่ได้เข้าสู่ระบบ";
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
