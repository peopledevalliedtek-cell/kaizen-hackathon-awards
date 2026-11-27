/* ===== AwardCalc: pure scoring logic (integer arithmetic, no float drift) ===== */
const AwardCalc = (() => {
  const DEFAULT_CATEGORIES = {
    KAIZEN: {
      label: "KAIZEN",
      thai: "กิจกรรมไคเซน",
      returnMax: 12.6, // avg <= 12.60 -> return to unit ; >= 12.61 -> executive round
      criteria: [
        { id: "k1", name: "ผลลัพธ์ที่เกิดขึ้น", max: 5,
          desc: "1.1 ผลที่วัดได้ (รายได้ ผลผลิต เวลา วัสดุ) และ 1.2 ผลที่วัดไม่ได้ (คุณภาพ ความปลอดภัย ขวัญกำลังใจ ความพึงพอใจลูกค้า)" },
        { id: "k2", name: "การประยุกต์ใช้", max: 5,
          desc: "นำไปใช้ด้านอื่นได้อย่างกว้างขวาง และดัดแปลงใช้กับหน่วยงานอื่นได้" },
        { id: "k3", name: "ความสมบูรณ์", max: 5,
          desc: "ถูกนำไปใช้จริง มีการติดตามผล ต้องการปรับปรุงเล็กน้อย" },
        { id: "k4", name: "ความคิดริเริ่ม", max: 5,
          desc: "มีความคิดสร้างสรรค์ นำเสนอแนวคิดที่แตกต่างจากที่เคยมี" },
        { id: "k5", name: "ความพยายาม", max: 5,
          desc: "ความมุ่งมั่น กระตือรือร้นในการค้นหา ทดลอง ปรับปรุงงานเล็กๆ ทุกวันให้เกิดผลยั่งยืน" }
      ]
    },
    HACKATHON: {
      label: "HACKATHON",
      thai: "แฮกกาธอน",
      returnMax: null, // เกณฑ์ 12.60 เป็นกติกาของไคเซน ถ้าต้องใช้กับ Hackathon ให้ตั้งในแท็บ "เกณฑ์"
      criteria: [] // เติมด้านล่าง: ใช้เกณฑ์เดียวกับไคเซน
    }
  };

  DEFAULT_CATEGORIES.HACKATHON.criteria = DEFAULT_CATEGORIES.KAIZEN.criteria.map((c) => ({ ...c, id: "h" + c.id.slice(1) }));

  // round-half-up of (sum*100/n) using integers only
  const cents = (sum, n) => (n > 0 ? Math.floor((sum * 200 + n) / (2 * n)) : null);
  const maxTotal = (criteria) => criteria.reduce((a, c) => a + (c.max || 5), 0);

  // one judge's total for one project; null unless EVERY criterion has a valid integer score
  function entryTotal(criteria, s) {
    if (!s) return null;
    let t = 0;
    for (const c of criteria) {
      const v = s[c.id];
      if (!Number.isInteger(v) || v < 1 || v > (c.max || 5)) return null;
      t += v;
    }
    return t;
  }

  /**
   * projects: [{id,title,...}]
   * judges: { judgeId: { entries: { projectId: { s:{critId:int}, ts } } } }
   */
  function aggregate(cat, projects, judges) {
    const criteria = cat.criteria;
    const mt = maxTotal(criteria);
    const rows = projects.map((p) => {
      let sum = 0, n = 0;
      const cs = {};
      criteria.forEach((c) => (cs[c.id] = 0));
      const perJudge = {};
      let lastTs = 0;
      for (const [jid, jd] of Object.entries(judges)) {
        const e = jd && jd.entries && jd.entries[p.id];
        const t = entryTotal(criteria, e && e.s);
        if (t == null) continue;
        n++; sum += t; perJudge[jid] = t;
        criteria.forEach((c) => (cs[c.id] += e.s[c.id]));
        if (e.ts > lastTs) lastTs = e.ts;
      }
      const c100 = cents(sum, n);
      const crit = criteria.map((c) => ({ id: c.id, cents: cents(cs[c.id], n), max: c.max || 5 }));
      let status = "pending";
      if (n > 0) {
        status = cat.returnMax == null ? "scored" : (c100 > Math.round(cat.returnMax * 100) ? "pass" : "return");
      }
      return {
        id: p.id, project: p, n, sum, cents: c100, avg: c100 == null ? null : c100 / 100,
        maxTotal: mt, pct: c100 == null ? null : (c100 / 100) / mt * 100, crit, perJudge, status, lastTs, rank: null
      };
    });
    const scored = rows.filter((r) => r.n > 0).sort((a, b) => b.cents - a.cents || String(a.project.title).localeCompare(String(b.project.title)));
    let prev = null, rk = 0;
    scored.forEach((r, i) => { if (r.cents !== prev) { rk = i + 1; prev = r.cents; } r.rank = rk; });
    scored.forEach((r) => { r.tie = scored.filter((x) => x.rank === r.rank).length > 1; });
    const unscored = rows.filter((r) => r.n === 0);
    return { rows: scored.concat(unscored), scored, maxTotal: mt };
  }

  return { DEFAULT_CATEGORIES, cents, maxTotal, entryTotal, aggregate };
})();
if (typeof module !== "undefined") module.exports = AwardCalc;
