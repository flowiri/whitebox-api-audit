# Changelog

Mỗi lần sửa skill: tăng `version` trong `plugins/offsec-skills/.claude-plugin/plugin.json` và ghi vào đây.

## 2.0.0
- Đổi tên marketplace và plugin thành `offsec-skills` ; repo GitHub đổi thành `flowiri/offsec-skills` (GitHub chuyển hướng từ tên cũ). Người dùng bản cũ cần gỡ và cài lại (xem README).
- Skill mới `website-crawler`: trace API qua thao tác UI thật (Claude in Chrome), nguyên tắc an toàn (chỉ liệt kê API ảnh hưởng availability/gửi ra ngoài, tiền tố dữ liệu test, dọn dẹp, không click DOM), playbook thao tác UI, định dạng Excel inventory; script `build_inventory.py` dựng workbook, chia việc N người theo mục trọn vẹn và xuất danh sách `METHOD /path`.
- `check-before-push.ps1` kiểm frontmatter của mọi skill và đóng zip riêng từng skill.

## 1.3.0
- Bước 4: coi các điểm render HTML (`dangerouslySetInnerHTML`, `v-html`, `innerHTML`, `<iframe srcDoc>`, widget HTML/khảo sát/rich-text bên thứ ba) là một loại điểm ra quyết định phải rà.
- Nhóm Stored XSS: thêm mục thư viện bên thứ ba render HTML thô khi thiếu DOMPurify (SurveyJS `html`-question, `allowHtmlInTitles`, markdown), kiểm cả trang công khai, và nhắc chạy thử payload thay vì chỉ đọc sanitizer.

## 1.2.0
- Nhóm lỗi Injection: thêm **Stored XSS qua HTML người dùng soạn** — rà cả bộ lọc backend (allowlist vs danh sách cấm; vector `<iframe srcdoc>` lồng, `<svg><script>`, `<base>`, `formaction`) lẫn nơi render frontend (`dangerouslySetInnerHTML`, `v-html`, `<iframe srcDoc>` thiếu `sandbox`), và khai thác chéo người dùng chuỗi với token lộ ở endpoint session.

## 1.1.0
- Đổi tên thống nhất: repo, marketplace, plugin và skill đều là `whitebox-api-audit` (trước là `whitebox-audit` / `offsec-skills`).
- Đọc scope Excel không cần thư viện; đối chiếu hợp đồng API trước khi báo lỗi.
- Liệt kê mọi đường tới cùng một thao tác; thử vòng lặp phân quyền trên tập rỗng.
- Hành vi framework: Next.js catch-all + WHATWG URL, Spring Security 6 / Boot 4 `StrictHttpFirewall`.
- Nhóm lỗi mới: trusted header, BFF ghép path, token lộ ở session endpoint, rate limit theo XFF, open redirect qua short link, endpoint không xác thực tích điểm, controller mock ở production.
- Case study ẩn danh BFF + trusted header; script mẫu `proxy-path-normalization-sim.mjs`.
- Bước 5 chạy được khi không cài agent (dùng `agents/audit-verifier.md` đi kèm skill).

## 1.0.0
- Bản đầu: SKILL.md, references, agent audit-verifier.
