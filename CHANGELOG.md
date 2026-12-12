# Changelog

Mỗi lần sửa skill: tăng `version` trong `plugins/offsec-skills/.claude-plugin/plugin.json` và ghi vào đây.

## 2.1.0
- Bước 3 (`decision-point-exercise.md`): mỗi rule phải được thử với **mọi hình dạng path** mà rule đó có thể nhắm tới (suffix ngay sau prefix, có một id, nhiều id, chỉ prefix; với rule có ràng buộc số segment thì thử đúng số đó và ±1), không chỉ một mẫu. Generator chỉ sinh một dạng thì không chạm tới chỗ các rule chồng lên nhau ở path ngắn nhất.
- Bước 5: chờ verifier trả kết quả rồi mới chốt báo cáo; không tạo được subagent thì thử lại một lần, sau đó chuyển sang tự phản biện; ghi rõ bước phản biện đã chạy theo cách nào.
- `audit-verifier`: tự viết phần sinh input khi chạy lại mô phỏng, không dùng lại generator của người audit, để không thừa hưởng điểm mù của nó.
- Đo trên một bộ dữ liệu nội bộ (n=3 audit đầy đủ và n=5 bài đo tập trung mỗi bản): không kém hơn 2.0.0; bộ dữ liệu đã bão hòa nên chưa đo được mức cải thiện.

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
