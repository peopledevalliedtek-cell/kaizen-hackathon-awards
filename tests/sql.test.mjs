import { PGlite } from "@electric-sql/pglite";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import assert from "node:assert";
const require = createRequire(import.meta.url);
const A = require("../calc.js");

const db = new PGlite();
// --- stub the Supabase pieces that schema.sql expects ---
await db.exec(`
  create role anon nologin; create role authenticated nologin;
  create schema auth;
  create function auth.jwt() returns jsonb language sql stable as
    $$ select coalesce(nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb $$;
  grant usage on schema auth to authenticated, anon;
  grant execute on function auth.jwt() to authenticated, anon;
`);
let sql = readFileSync("../schema.sql", "utf8").replace("CHANGE_ME@your-company.com", "boss@co.com");
await db.exec(sql);

const as = async (email, fn) => {
  await db.exec("begin");
  try {
    await db.exec(`set local role authenticated; select set_config('request.jwt.claims', '${JSON.stringify({ email })}', true)`);
    return await fn();
  } finally { await db.exec("rollback"); }
};
// commit variant (for setup that must persist)
const asCommit = async (email, fn) => {
  await db.exec("begin");
  await db.exec(`set local role authenticated; select set_config('request.jwt.claims', '${JSON.stringify({ email })}', true)`);
  try { const r = await fn(); await db.exec("commit"); return r; } catch (e) { await db.exec("rollback"); throw e; }
};
const fails = async (label, fn) => {
  await db.exec("savepoint sp");
  let ok = false;
  try { await fn(); } catch (e) { ok = true; }
  await db.exec(ok ? "rollback to savepoint sp" : "release savepoint sp");
  assert.ok(ok, "should have failed: " + label);
};
const q = (s, p) => db.query(s, p);

// setup (as admin, persisted)
await asCommit("boss@co.com", async () => {
  for (let i = 1; i <= 5; i++) await q("insert into members(email, role) values ($1,'judge')", [`j${i}@co.com`]);
  await q("insert into projects(id, year, category, title) values ('00000000-0000-0000-0000-000000000001', 2026, 'KAIZEN', 'P1')");
  await q("insert into projects(id, year, category, title) values ('00000000-0000-0000-0000-000000000002', 2026, 'HACKATHON', 'H1')");
});
const P1 = "00000000-0000-0000-0000-000000000001", H1 = "00000000-0000-0000-0000-000000000002";
const good = { k1: 3, k2: 3, k3: 3, k4: 3, k5: 3 };
const ins = (pid, email, s) => q("insert into scores(project_id, judge_email, scores) values ($1,$2,$3)", [pid, email, JSON.stringify(s)]);

// 1) non-member sees nothing, writes nothing
await as("stranger@x.com", async () => {
  assert.strictEqual((await q("select * from projects")).rows.length, 0);
  assert.strictEqual((await q("select * from categories")).rows.length, 0);
  await fails("stranger insert score", () => ins(P1, "stranger@x.com", good));
});
// 2) judge can read projects, cannot write projects/members/categories
await as("j1@co.com", async () => {
  assert.strictEqual((await q("select * from projects")).rows.length, 2);
  await fails("judge insert project", () => q("insert into projects(year,category,title) values (2026,'KAIZEN','x')"));
  await fails("judge self-promote", () => q("insert into members(email,role) values ('j1x@co.com','admin')"));
  await fails("judge update category", async () => { const r = await q("update categories set return_max = 0 where code='KAIZEN'"); if (r.affectedRows === 0) throw new Error("0 rows"); });
});
// 3) validation: range / missing / non-integer / other-judge
await as("j1@co.com", async () => {
  await fails("score 6", () => ins(P1, "j1@co.com", { ...good, k1: 6 }));
  await fails("score 0", () => ins(P1, "j1@co.com", { ...good, k1: 0 }));
  await fails("score 3.5", () => ins(P1, "j1@co.com", { ...good, k1: 3.5 }));
  await fails("missing key", () => ins(P1, "j1@co.com", { k1: 3 }));
  await fails("string value", () => ins(P1, "j1@co.com", { ...good, k1: "3" }));
  await fails("impersonate j2", () => ins(P1, "j2@co.com", good));
  await fails("hackathon criteria on kaizen", () => ins(P1, "j1@co.com", { h1: 5, h2: 5, h3: 5, h4: 5, h5: 5 }));
  await ins(P1, "j1@co.com", { ...good, extra: 99 });                           // extra key stripped
  const r = await q("select scores from scores"); assert.deepStrictEqual(r.rows[0].scores, good);
});
// 4) hackathon uses the same 1..5 criteria as kaizen
await as("j1@co.com", async () => {
  await ins(H1, "j1@co.com", { h1: 5, h2: 1, h3: 5, h4: 5, h5: 5 });
  await fails("6 > max 5", () => ins(H1, "j1@co.com", { h1: 6, h2: 1, h3: 5, h4: 5, h5: 5 }));
});
// persist some scores for isolation tests
await asCommit("j1@co.com", () => ins(P1, "j1@co.com", good));
await asCommit("j2@co.com", () => ins(P1, "j2@co.com", { k1: 4, k2: 4, k3: 4, k4: 4, k5: 4 }));
// 5) isolation: judge sees only own ; admin sees all
await as("j2@co.com", async () => { const r = await q("select judge_email from scores"); assert.deepStrictEqual(r.rows.map((x) => x.judge_email), ["j2@co.com"]); });
await as("boss@co.com", async () => { assert.strictEqual((await q("select * from scores")).rows.length, 2); });
// judge can edit own (update), cannot touch other's
await as("j2@co.com", async () => {
  await q("update scores set scores = $1 where project_id=$2 and judge_email='j2@co.com'", [JSON.stringify({ k1: 5, k2: 5, k3: 5, k4: 5, k5: 5 }), P1]);
  const r = await q("update scores set note='hack' where judge_email='j1@co.com'"); assert.strictEqual(r.affectedRows, 0);
  const d = await q("delete from scores"); assert.strictEqual(d.affectedRows, 0);
});
// 6) lock: judges cannot write; admin unlocks
await asCommit("boss@co.com", () => q("insert into cycles(year, category, locked) values (2026,'KAIZEN',true)"));
await as("j3@co.com", () => fails("locked insert", () => ins(P1, "j3@co.com", good)));
await as("j1@co.com", () => fails("locked update", async () => { const r = await q("update scores set note='x' where judge_email='j1@co.com'"); if (r.affectedRows === 0) throw new Error("0 rows"); }));
await asCommit("boss@co.com", () => q("update cycles set locked=false where year=2026 and category='KAIZEN'"));
await as("j3@co.com", async () => { await ins(P1, "j3@co.com", good); });
// 7) admin can also score as judge, and can delete
await as("boss@co.com", async () => { await ins(P1, "boss@co.com", good); const d = await q("delete from scores where judge_email='boss@co.com'"); assert.strictEqual(d.affectedRows, 1); });
// 8) member-email is case-insensitive via jwt_email()
await as("J1@CO.COM", async () => { assert.strictEqual((await q("select * from projects")).rows.length, 2); });

// 9) FUZZ: SQL view rounding == JS AwardCalc (cents) for random score sets
const cat = A.DEFAULT_CATEGORIES.KAIZEN;
const fp = "00000000-0000-0000-0000-0000000000ff";
await asCommit("boss@co.com", async () => { await q("delete from scores"); await q("insert into projects(id,year,category,title) values ($1,2027,'KAIZEN','fuzz')", [fp]); for (let i = 6; i <= 12; i++) await q("insert into members(email, role) values ($1,'judge')", [`j${i}@co.com`]); });
let mism = 0;
for (let round = 0; round < 150; round++) {
  const n = 1 + Math.floor(Math.random() * 12); const judges = {};
  await asCommit("boss@co.com", () => q("delete from scores where project_id=$1", [fp]));
  for (let j = 0; j < n; j++) {
    const email = j < 5 ? `j${j + 1}@co.com` : j < 12 ? `j${j + 1}@co.com` : "boss@co.com";
    const s = Object.fromEntries(cat.criteria.map((c) => [c.id, 1 + Math.floor(Math.random() * 5)]));
    await asCommit(email, () => ins(fp, email, s)); judges[email] = { entries: { x: { s, ts: 1 } } };
  }
  const js = A.aggregate(cat, [{ id: "x", title: "t" }], judges).rows[0];
  const row = await as("boss@co.com", () => q("select avg_total, n_judges from v_project_results where project_id=$1", [fp]));
  const sqlCents = Math.round(Number(row.rows[0].avg_total) * 100);
  if (sqlCents !== js.cents || Number(row.rows[0].n_judges) !== js.n) { mism++; console.log("MISMATCH", js.cents, sqlCents, n); }
}
assert.strictEqual(mism, 0);
console.log("ALL SQL TESTS PASSED (RLS, validation, lock, isolation, 150 SQL-vs-JS rounding fuzz cases)");
