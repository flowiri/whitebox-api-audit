// Mô phỏng BFF Next.js catch-all `[...path]` ghép path rồi `fetch` tới backend.
// Cách dùng: copy sang audit-work/scripts/, thay ROUTES/guard() bằng logic THẬT trong code, chạy `node <file>`.
// Giả định (kiểm lại theo version Next): mỗi segment được decodeURIComponent 1 lần;
// `.`/`..`/`%2e`/`%2e%2e` đứng riêng đã bị WHATWG URL chuẩn hóa trước handler.
// Nơi thực thi: new URL(`${base}/${path.join('/')}`) (fetch/undici) chuẩn hóa dot-segment lần nữa.

const BASE = 'https://gateway.example/svc';            // base URL của prefix đang thử
const PREFIX_SEGMENTS = 2;                             // số segment của route BFF, vd /api/proxy/[...path] = 2

// TODO: thay bằng logic guard thật (so khớp, thứ tự, mặc định).
function guard(path) {
  if (path[0] === 'admin-api' && path[1] === 'policies') return 'GUARDED: admin role required';
  if (path[0] === 'events-api' && path[2] === 'events') return 'BLOCKED in production';
  return 'NO GUARD (default backend)';
}

function nextParams(raw) {
  const u = new URL(raw, 'https://app.example');
  const segs = u.pathname.split('/').filter(Boolean);
  return { path: segs.slice(PREFIX_SEGMENTS).map(decodeURIComponent), search: u.search };
}

const inputs = process.argv.slice(2).length ? process.argv.slice(2) : [
  '/api/proxy/admin-api/policies',
  '/api/proxy/admin-api/%252e/policies',
  '/api/proxy/admin-api/.%2fpolicies',
  '/api/proxy/x/..%2fadmin-api/policies',
  '/api/proxy/events-api/v1/%252e/events',
  '/api/proxy/other/%252e%252e/%252e%252e/escape',
  '/api/proxy/admin-api/./policies',      // đối chứng: Next chuẩn hóa trước handler
];

for (const raw of inputs) {
  const p = nextParams(raw);
  const target = new URL(`${BASE}/${p.path.join('/')}${p.search}`).href;
  console.log(`${raw}\n  params.path=${JSON.stringify(p.path)}\n  guard=${guard(p.path)}\n  fetch -> ${target}\n`);
}
