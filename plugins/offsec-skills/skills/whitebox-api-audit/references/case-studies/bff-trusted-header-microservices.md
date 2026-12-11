# Case study: Next.js BFF + microservice tin header + service tự verify JWT

Đã ẩn danh: không chứa tên hệ thống, đường dẫn hay dữ liệu thật của khách hàng.

## Kiến trúc
- Frontend Next.js có BFF `/api/<prefix>/[...path]`: đọc session (Auth.js/NextAuth, IdP doanh nghiệp), chọn backend theo `path[0]`, gắn `X-User-Roles`/`X-User-Email` rồi `fetch` qua API gateway.
- Service A (Spring Boot) tự verify JWT, phân quyền theo claim role dạng `<app>:<module>:<BU>:<role>` + data scope (creator/owner grant). Đây là phần **an toàn**.
- Service B, C (Spring Boot) chạy chế độ `TRUSTED_HEADER`: chỉ đọc header do BFF/gateway gắn.
- Trang công khai (Next.js) cho người dùng cuối, rate limit in-memory.

## Những gì tìm được và bước nào tìm ra
| Finding | Bước phát hiện | Bài học |
|---|---|---|
| Guard BFF so trên `params.path` (đã decode 1 lần), sau đó `fetch` chuẩn hóa dot-segment → `%252e`, `.%2f`, `..%2f` né guard | Bước 3, script mô phỏng | Chỉ đọc code thì thấy `===` "chặt". Phải mô phỏng đúng chuỗi decode của framework. Dự án đã tự vá cho một service (allowlist chặt) nhưng không cho các prefix khác: tìm chỗ dự án **đã biết** kỹ thuật tấn công rồi kiểm các chỗ còn lại. |
| Cùng cơ chế nhưng `..` đổi sang host/prefix khác | Verifier | Tách thành finding riêng: cách sửa khác (kiểm URL đích bắt đầu bằng base URL). |
| Service tin header, tài liệu bàn giao ghi "chưa enforce NetworkPolicy" | Bước 1 + đọc `docs/` | Bằng chứng hạ tầng thường nằm trong HANDOFF/ADR chứ không trong code. |
| Hai route sửa cùng một đối tượng: route quản lý gọi `authorizeEdit` (duyệt mọi con), route trong module con chỉ kiểm quyền trên `?parentId=` do client chọn | Verifier (khi kiểm một finding "xem" bị cho là trùng) | Liệt kê mọi đường tới cùng thao tác. Finding bị đánh giá "trùng" vẫn nên mở rộng sang thao tác ghi. |
| `authorizeEdit` lặp trên danh sách con → rỗng thì cho qua | Bước 3 lần theo thủ công | Luôn thử đối tượng không có phần tử con. |
| Endpoint `/public/...` tạo short link không cần quyền, đích tùy ý; user đăng nhập gọi được qua generic proxy BFF | Bước 1 + verifier | "Public" không chỉ là "ẩn danh từ internet": kiểm cả đường qua BFF. So với endpoint cùng chức năng có `@PreAuthorize`. |
| Endpoint permitAll tích điểm thưởng cho ID người nhận lấy từ body | Bước 1 (lối vào không cơ chế phân quyền) | Lần tới side effect cuối (gọi API điểm thưởng) để đánh giá tác động. |
| Rate limit theo `X-Forwarded-For[0]`; khi >N key thì xóa cả cửa sổ còn hiệu lực | Bước 4 + verifier | Đọc cả hàm dọn bộ nhớ, không chỉ hàm kiểm. |
| `/api/auth/session` trả access token | Bước 4 | Kiểm callback `session` của Auth.js. |

## Kết luận bị bác bỏ (không phải lỗi)
- "Publish chỉ cần role author, tài liệu nói cần reviewer": hợp đồng OpenAPI hiện hành ghi rõ không có bước duyệt. Tài liệu giả định cũ đã lỗi thời. → Đối chiếu hợp đồng trước khi báo.
- "Admin xem mọi đối tượng trong BU": javadoc ghi là thiết kế. Báo ở mức thấp với lý do rủi ro (ranh giới BU), không báo là IDOR.

## Chưa giải quyết được (do thiếu source hạ tầng)
Gateway có ghi đè header không; biến môi trường bật tính năng đổi role ở production; ingress có ghi đè XFF không; route nào được gateway mở ra internet. Mỗi mục ghi rõ cần file nào (policy gateway, ConfigMap, manifest ingress).
