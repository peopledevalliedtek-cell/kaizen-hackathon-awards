// Edge Function: pin-login  (Deploy แบบ "Verify JWT" = OFF เพราะผู้ใช้ยังไม่ได้ล็อกอิน)
// รับ { pin } → หาอีเมลกรรมการ → ออก token ให้เบราว์เซอร์เปิดเซสชันด้วย verifyOtp
// จำกัดการเดา: ผิดเกิน 8 ครั้ง/10 นาที ต่อ IP, และเกิน 300 ครั้ง/10 นาที ทั้งระบบ
import { createClient } from "jsr:@supabase/supabase-js@2";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (b: unknown, s = 200) =>
  new Response(JSON.stringify(b), { status: s, headers: { ...cors, "Content-Type": "application/json" } });

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return json({ error: "method not allowed" }, 405);
  let pin = "";
  try { pin = String((await req.json()).pin ?? ""); } catch { /* ignore */ }
  if (!/^[0-9]{6}$/.test(pin)) return json({ error: "PIN ต้องเป็นตัวเลข 6 หลัก" }, 400);

  const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
  const ip = (req.headers.get("x-forwarded-for") || "").split(",")[0].trim() || "unknown";
  const since = new Date(Date.now() - 10 * 60 * 1000).toISOString();
  const [a, g] = await Promise.all([
    sb.from("pin_attempts").select("id", { count: "exact", head: true }).eq("ip", ip).gte("at", since),
    sb.from("pin_attempts").select("id", { count: "exact", head: true }).gte("at", since),
  ]);
  if ((a.count ?? 0) >= 8 || (g.count ?? 0) >= 300) {
    return json({ error: "ลอง PIN ผิดหลายครั้งเกินไป กรุณารอ 10 นาทีแล้วลองใหม่" }, 429);
  }

  const { data: email } = await sb.rpc("pin_lookup", { p_pin: pin });
  if (!email) {
    await sb.from("pin_attempts").insert({ ip });
    await sb.from("pin_attempts").delete().lt("at", new Date(Date.now() - 24 * 3600 * 1000).toISOString());
    return json({ error: "PIN ไม่ถูกต้อง" }, 401);
  }
  const { data, error } = await sb.auth.admin.generateLink({ type: "magiclink", email });
  const th = data?.properties?.hashed_token;
  if (error || !th) return json({ error: "สร้างเซสชันไม่สำเร็จ" }, 500);
  return json({ token_hash: th });
});
