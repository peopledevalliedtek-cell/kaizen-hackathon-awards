/* ===== Store: the ONLY place that talks to a database =====
 * Two implementations with the same interface:
 *   SupabaseStore  - production (needs config.js)
 *   MemoryStore    - local preview/testing, no database (data lost on reload)
 * To move to another backend (own Postgres API, etc.) write a third object with the same methods.
 *
 * Shapes handed to the UI:
 *   config   {categories:{CODE:{thai,returnMax,criteria}}, cycles:{"2026_KAIZEN":{locked,expected}}}
 *   projects [{id,year,type,title,team,dept,month,desc}]
 *   scores   {judgeEmail:{entries:{projectId:{s:{critId:int},note,ts}}}}   (judge sees only own)
 *   results  {"2026_KAIZEN":{year,type,closedAt,maxTotal,returnMax,criteria,rows}}
 *   members  [{email,role,display_name}]
 */
const Store = (() => {
  const CFG = (typeof window !== "undefined" && window.APP_CONFIG) || {};
  const loadScript = (src) => new Promise((res, rej) => { const s = document.createElement("script"); s.src = src; s.onload = res; s.onerror = () => rej(new Error("โหลด " + src + " ไม่ได้")); document.head.append(s); });
  const keyOf = (y, c) => y + "_" + c;
  const ck = (r) => { if (r.error) throw r.error; return r; };

  /* ---------------- Supabase ---------------- */
  const SupabaseStore = (() => {
    let sb, email = null, H = {}, timers = {};
    const F = {
      async config() {
        const [c, y] = await Promise.all([sb.from("categories").select("*"), sb.from("cycles").select("*")]).then((rs) => rs.map(ck));
        const cfg = { categories: {}, cycles: {} };
        c.data.forEach((r) => (cfg.categories[r.code] = { thai: r.label, returnMax: r.return_max == null ? null : Number(r.return_max), criteria: r.criteria }));
        y.data.forEach((r) => (cfg.cycles[keyOf(r.year, r.category)] = { locked: r.locked, expected: r.expected_judges }));
        H.config && H.config(cfg);
      },
      async projects() {
        const r = ck(await sb.from("projects").select("*").order("created_at"));
        H.projects && H.projects(r.data.map((p) => ({ id: p.id, year: p.year, type: p.category, title: p.title, team: p.team, dept: p.dept, month: p.month, desc: p.description })));
      },
      async scores() {
        const r = ck(await sb.from("scores").select("*"));
        const out = {};
        r.data.forEach((x) => { (out[x.judge_email] = out[x.judge_email] || { entries: {} }).entries[x.project_id] = { s: x.scores, note: x.note, ts: Date.parse(x.updated_at) }; });
        H.scores && H.scores(out);
      },
      async results() {
        const r = ck(await sb.from("results").select("*"));
        const out = {};
        r.data.forEach((x) => (out[keyOf(x.year, x.category)] = { year: x.year, type: x.category, closedAt: Date.parse(x.closed_at), maxTotal: x.max_total, returnMax: x.return_max == null ? null : Number(x.return_max), criteria: x.criteria, rows: x.rows }));
        H.results && H.results(out);
      },
      async members() { const r = ck(await sb.from("members").select("*").order("created_at")); H.members && H.members(r.data); }
    };
    const later = (k) => { clearTimeout(timers[k]); timers[k] = setTimeout(() => F[k]().catch((e) => console.warn(k, e)), 150); };
    return {
      mode: "supabase",
      async init() {
        if (!CFG.supabaseUrl || !CFG.supabaseAnonKey) throw new Error("ยังไม่ได้ตั้งค่า config.js");
        if (!window.supabase) await loadScript("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2");
        sb = window.supabase.createClient(CFG.supabaseUrl, CFG.supabaseAnonKey, { auth: { persistSession: true, detectSessionInUrl: true } });
        const { data } = await sb.auth.getSession();
        if (!data.session) return { email: null };
        email = (data.session.user.email || "").toLowerCase();
        const me = ck(await sb.from("members").select("role,display_name").eq("email", email).maybeSingle());
        return { email, role: me.data ? me.data.role : "none", name: me.data && me.data.display_name };
      },
      async signInPassword(addr, pw) { ck(await sb.auth.signInWithPassword({ email: addr.trim(), password: pw })); },
      async signInPin(pin) {
        const r = await fetch(CFG.supabaseUrl + "/functions/v1/pin-login", { method: "POST", headers: { "Content-Type": "application/json", apikey: CFG.supabaseAnonKey }, body: JSON.stringify({ pin: String(pin) }) });
        const j = await r.json().catch(() => ({}));
        if (!r.ok || !j.token_hash) throw new Error(j.error || "เข้าสู่ระบบด้วย PIN ไม่สำเร็จ");
        ck(await sb.auth.verifyOtp({ token_hash: j.token_hash, type: "magiclink" }));
      },
      async pinStatus() { const r = ck(await sb.rpc("pin_status")); return (r.data || []).map((x) => (typeof x === "string" ? x : Object.values(x)[0])); },
      async setPin(email, pin) { ck(await sb.rpc("set_member_pin", { p_email: email, p_pin: pin })); },
      async clearPin(email) { ck(await sb.rpc("clear_member_pin", { p_email: email })); },
      async signIn(addr) { ck(await sb.auth.signInWithOtp({ email: addr.trim(), options: { emailRedirectTo: location.origin + location.pathname } })); },
      async signOut() { await sb.auth.signOut(); location.reload(); },
      subscribe(handlers, role) {
        H = handlers;
        const tables = ["config", "projects", "scores", "results"].concat(role === "admin" ? ["members"] : []);
        tables.forEach((k) => F[k]().catch((e) => console.warn(k, e)));
        const map = { categories: "config", cycles: "config", projects: "projects", scores: "scores", results: "results", members: "members" };
        const ch = sb.channel("awards");
        Object.keys(map).forEach((t) => { if (map[t] !== "members" || role === "admin") ch.on("postgres_changes", { event: "*", schema: "public", table: t }, () => later(map[t])); });
        ch.subscribe();
        setInterval(() => tables.forEach((k) => later(k)), 30000); // safety net if Realtime is off
      },
      async saveScore(pid, e) { ck(await sb.from("scores").upsert({ project_id: pid, judge_email: email, scores: e.s, note: e.note || null }, { onConflict: "project_id,judge_email" })); later("scores"); },
      async addProject(p) { ck(await sb.from("projects").insert({ year: p.year, category: p.type, title: p.title, team: p.team || null, dept: p.dept || null, month: p.month || null })); later("projects"); },
      async updateProject(id, f) { ck(await sb.from("projects").update({ title: f.title, team: f.team || null, dept: f.dept || null, month: f.month || null }).eq("id", id)); later("projects"); },
      async clearScores(ids) { if (ids.length) ck(await sb.from("scores").delete().in("project_id", ids)); later("scores"); },
      async deleteProject(id) { ck(await sb.from("projects").delete().eq("id", id)); later("projects"); later("scores"); },
      async saveCategory(code, v) { ck(await sb.from("categories").update({ criteria: v.criteria, return_max: v.returnMax, updated_at: new Date().toISOString() }).eq("code", code)); later("config"); },
      async setCycle(year, cat, f) {
        const row = { year, category: cat }; if ("locked" in f) row.locked = f.locked; if ("expected" in f) row.expected_judges = f.expected;
        ck(await sb.from("cycles").upsert(row, { onConflict: "year,category" })); later("config");
      },
      async saveResult(o) { ck(await sb.from("results").upsert({ year: o.year, category: o.type, closed_at: new Date().toISOString(), max_total: o.maxTotal, return_max: o.returnMax, criteria: o.criteria, rows: o.rows }, { onConflict: "year,category" })); later("results"); },
      async addMember(m) { ck(await sb.from("members").insert({ email: m.email.trim().toLowerCase(), role: m.role, display_name: m.display_name || null })); later("members"); },
      async removeMember(e) { ck(await sb.from("members").delete().eq("email", e)); later("members"); }
    };
  })();

  /* ---------------- Memory (preview / tests) ---------------- */
  const MemoryStore = (() => {
    const D = { config: { categories: {}, cycles: {} }, projects: [], scores: {}, results: {}, members: [] };
    let H = {}, me = "admin@demo.local", role = "admin";
    const emit = (k) => setTimeout(() => {
      if (k === "config") H.config && H.config(JSON.parse(JSON.stringify(D.config)));
      if (k === "projects") H.projects && H.projects(D.projects.slice());
      if (k === "results") H.results && H.results(JSON.parse(JSON.stringify(D.results)));
      if (k === "members") H.members && H.members(D.members.slice());
      if (k === "scores") { const o = role === "admin" ? D.scores : { [me]: D.scores[me] || { entries: {} } }; H.scores && H.scores(JSON.parse(JSON.stringify(o))); }
    }, 0);
    return {
      mode: "memory",
      async init() {
        const q = new URLSearchParams(location.search); role = q.get("role") === "judge" ? "judge" : "admin";
        me = role === "admin" ? "admin@demo.local" : "judge1@demo.local";
        D.members = [{ email: "admin@demo.local", role: "admin", display_name: "ผู้ดูแลระบบ" }, { email: "judge1@demo.local", role: "judge", display_name: "กรรมการ 1" }];
        const y = new Date().getFullYear();
        ["โครงการลดเวลาเปลี่ยนแม่พิมพ์", "ระบบแจ้งเตือนอัตโนมัติ", "จัดเรียงคลังสินค้าใหม่"].forEach((t, i) => D.projects.push({ id: "m" + i, year: y, type: "KAIZEN", title: t, team: "ทีม " + "ABC"[i], dept: "แผนก " + (i + 1) }));
        return { email: me, role, name: me };
      },
      async signIn() {}, async signInPassword() {}, async signInPin() {}, async signOut() { location.reload(); },
      async pinStatus() { return Object.keys(D.pins || {}); },
      async setPin(email, pin) { D.pins = D.pins || {}; if (!/^[0-9]{6}$/.test(pin)) throw new Error("PIN ต้องเป็นตัวเลข 6 หลัก"); if (Object.entries(D.pins).some(([e, p]) => e !== email && p === pin)) throw new Error("PIN นี้ถูกใช้แล้ว"); D.pins[email] = pin; },
      async clearPin(email) { if (D.pins) delete D.pins[email]; },
      subscribe(h) { H = h; ["config", "projects", "scores", "results", "members"].forEach(emit); },
      async saveScore(pid, e) { (D.scores[me] = D.scores[me] || { entries: {} }).entries[pid] = { s: e.s, note: e.note, ts: Date.now() }; emit("scores"); },
      async addProject(p) { D.projects.push({ id: "m" + Math.random().toString(36).slice(2, 8), ...p }); emit("projects"); },
      async updateProject(id, f) { D.projects = D.projects.map((p) => (p.id === id ? { ...p, ...f } : p)); emit("projects"); },
      async clearScores(ids) { Object.values(D.scores).forEach((u) => ids.forEach((i) => delete u.entries[i])); emit("scores"); },
      async deleteProject(id) { D.projects = D.projects.filter((p) => p.id !== id); emit("projects"); },
      async saveCategory(code, v) { D.config.categories[code] = { ...(D.config.categories[code] || {}), ...v }; emit("config"); },
      async setCycle(y, c, f) { const k = keyOf(y, c); D.config.cycles[k] = { ...(D.config.cycles[k] || {}), ...f }; emit("config"); },
      async saveResult(o) { D.results[keyOf(o.year, o.type)] = { ...o, closedAt: Date.now() }; emit("results"); },
      async addMember(m) { D.members.push({ email: m.email.toLowerCase(), role: m.role, display_name: m.display_name }); emit("members"); },
      async removeMember(e) { D.members = D.members.filter((m) => m.email !== e); emit("members"); }
    };
  })();

  return CFG.supabaseUrl ? SupabaseStore : MemoryStore;
})();
