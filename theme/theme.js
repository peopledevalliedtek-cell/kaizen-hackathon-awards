/* ===== ALLIED-TEK theme: animation helpers (ไม่แตะ Auth/Supabase/ข้อมูล — แค่เอฟเฟกต์แสดงผล) ===== */
(function () {
  const reduce = matchMedia("(prefers-reduced-motion:reduce)").matches;
  const boot = () => {
    const main = document.getElementById("main");
    if (!main) return;
    /* 1) เนื้อหาเข้าฉากเมื่อสลับแท็บ/โหลดใหม่ */
    let enterT = 0, last = 0;
    new MutationObserver(() => {
      const now = Date.now();
      if (document.body.classList.contains("loginmode") || now - last < 900) return;
      last = now; main.classList.add("enter"); clearTimeout(enterT); enterT = setTimeout(() => main.classList.remove("enter"), 1300);
    }).observe(main, { childList: true });

    /* 2) แสงตามเมาส์บนการ์ด */
    document.addEventListener("pointermove", (e) => {
      const t = e.target.closest && e.target.closest(".card,.kpi,.pc"); if (!t) return;
      const r = t.getBoundingClientRect(); t.style.setProperty("--mx", (e.clientX - r.left) + "px"); t.style.setProperty("--my", (e.clientY - r.top) + "px");
    }, { passive: true });

    /* 3) ตัวเลข KPI นับขึ้น */
    if (reduce) return;
    const busy = new WeakSet(), shown = new WeakMap();
    const animate = (el) => {
      if (busy.has(el)) return;
      const txt = el.textContent.trim(), m = /^(-?\d+(?:\.\d+)?)(.*)$/.exec(txt); if (!m) return;
      const to = parseFloat(m[1]), dec = (m[1].split(".")[1] || "").length, suf = m[2], from = shown.has(el) ? shown.get(el) : 0;
      shown.set(el, to); if (from === to) return;
      busy.add(el); const t0 = performance.now(), dur = 750;
      const step = (t) => {
        const k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3);
        el.textContent = (from + (to - from) * e).toFixed(dec) + suf;
        if (k < 1) requestAnimationFrame(step); else { el.textContent = to.toFixed(dec) + suf; busy.delete(el); }
      };
      requestAnimationFrame(step);
    };
    new MutationObserver((ms) => {
      const seen = new Set();
      ms.forEach((m) => {
        const n = m.target.nodeType === 3 ? m.target.parentElement : m.target;
        const v = n && n.closest ? n.closest(".kpi .v") : null;
        if (v && !busy.has(v)) seen.add(v);
        if (m.addedNodes) m.addedNodes.forEach((a) => { if (a.querySelectorAll) a.querySelectorAll(".kpi .v").forEach((x) => !busy.has(x) && seen.add(x)); });
      });
      seen.forEach(animate);
    }).observe(main, { childList: true, subtree: true, characterData: true });
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
