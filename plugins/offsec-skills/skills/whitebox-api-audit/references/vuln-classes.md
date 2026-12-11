# Các nhóm lỗ hổng cần rà soát

Ưu tiên: lỗi logic, authorization, business flow, voucher/coupon, kiểm soát trạng thái, kiểm soát dữ liệu đầu vào, và các vấn đề nghiệp vụ đặc thù. Kiểm tra chéo giữa frontend, backend, API contract và tài liệu (nếu có) để hạn chế false positive.

## Phân quyền và xác thực
- Broken Access Control / IDOR / BOLA / BFLA: endpoint thiếu permission checker; endpoint "list" bỏ qua bộ lọc mà endpoint "index" có áp dụng; ID của đối tượng không được đối chiếu với owner, tenant, org hoặc branch.
- Thiếu xác thực, hoặc xác thực không đầy đủ: endpoint ẩn danh; SSO chấp nhận token mà không kiểm tra `iss`/`aud`/`tid`; tự động tạo tài khoản; liên kết tài khoản bằng thuộc tính thay đổi được (email).
- Phân quyền sai theo role, permission, tenant, branch, user group hoặc ownership; có cơ chế phân cấp (cấp thấp sửa được cấp cao không?).
- Phân quyền tại proxy/gateway: fail-open, không chuẩn hóa path, thứ tự ưu tiên rule, method thiếu rule, quyền không tương xứng (thao tác ghi hoặc reveal secret chỉ cần quyền View), ngữ cảnh actor/access-level không được truyền xuống downstream.
- Session/token: không rotate hoặc revoke; lấy userId từ token phía client thay vì DB; không kiểm tra trạng thái user khi refresh; cache quyền bị cũ sau khi đổi role; một số base controller bỏ qua kiểm tra revoke.
- **Trusted header** (backend tin `X-User-*`, `X-Roles`, `X-Forwarded-User` do gateway/BFF gắn mà không verify token): kiểm tra (1) BFF có dựng header mới hay chép header của client; (2) gateway có ghi đè header không (`exists-action="override"`); (3) có NetworkPolicy/mTLS/shared secret ngăn gọi thẳng pod không – tìm cả trong `docs/`, HANDOFF, ADR; (4) chế độ xác thực mặc định trong config. Thiếu bằng chứng cho (2)–(3) thì là finding có điều kiện, ghi rõ điều kiện.
- **BFF/proxy ghép path**: guard so trên segment trước chuẩn hóa còn nơi thực thi chuẩn hóa sau (xem mục framework trong `decision-point-exercise.md`); prefix lạ rơi về backend mặc định không guard; `..` thoát khỏi base path sang service khác cùng host gateway. Bypass guard cùng prefix và đổi đích sang prefix khác là hai finding riêng.
- **Hai đường tới cùng thao tác** (màn quản lý chung và màn chi tiết của module) có kiểm tra khác nhau; ID cha trong query (`?parentId=`) được kiểm quyền nhưng không đối chiếu với đối tượng trong path.
- **Token lộ ra trình duyệt**: session endpoint (NextAuth/Auth.js `/api/auth/session`, `/me`) trả access token của backend, làm mất lợi ích của mô hình BFF.
- Mass assignment / over-posting: DTO nhận các trường như `OrgId`, `Role`, `Status`, `IsAdmin`, `TenantId`, `Price`, `Discount`.
- Dữ liệu điều khiển phân quyền (bảng function, access, role, menu) có bị sửa được bởi người không đủ quyền không? Quyền có được so khớp bằng tên có thể đổi không?

## Logic nghiệp vụ
- Voucher, coupon, promotion, campaign, discount, reward, gift code: giới hạn số lần, ngân sách, thời gian, điều kiện áp dụng; chồng lấn chương trình; giá trị null làm mất giới hạn; kích hoạt mặc định.
- Thay đổi trạng thái trái phép: thiếu kiểm tra state machine; mở khóa không kiểm tra lại điều kiện.
- **Endpoint không xác thực gây tác động tài chính hoặc điểm thưởng** (tích điểm, claim, đổi quà) mà định danh người nhận (`userId`, `memberId`, `ssid`) lấy từ body thay vì token.
- **Controller mock/test** không gắn `@Profile`/`@Conditional`/biến môi trường, được đăng ký ở production và nằm trong danh sách permitAll.
- Race condition: double spend, dùng voucher song song, check-then-act không có lock hoặc ràng buộc DB.
- Validation chỉ có ở frontend; thiếu validation ở server.

## Injection
Không chỉ kiểm tra tham số đi vào `WHERE`. Trace mọi dữ liệu người dùng đi vào dynamic SQL ở những vị trí không bind được bằng parameter:
- `ORDER BY`, `GROUP BY`, dynamic `SELECT` field, dynamic table/column name, alias;
- native query build bằng `StringBuilder`, nối chuỗi, `string.Format`, hoặc custom query builder;
- các tham số `sort`, `pageable`, `filter`, `keyword`, `field`, `column`, `property`, `orderBy` được forward qua service nội bộ. Trace tới service nhận cuối cùng.

Không coi `Pageable`, `Sort` hay `NamedParameterJdbcTemplate` là an toàn mặc định, nếu input được dùng để tạo identifier hoặc biểu thức SQL. Kiểm tra cả các chuỗi danh sách (`"1,2,3"`) truyền vào stored procedure, vì SP có thể build dynamic SQL bên trong. Nếu không có source SP thì ghi vào mục "cần xác minh".

Ngoài SQL, kiểm tra thêm: command injection (tham số đưa vào CLI như wkhtmltopdf), SSRF (URL hoặc callback do người dùng kiểm soát), path traversal (kiểm tra prefix không có dấu phân cách, `..`, đường dẫn tuyệt đối), template injection, XSS lưu trữ qua dữ liệu admin.

**Stored XSS qua HTML người dùng soạn** (nội dung email/CMS, template, chữ ký, comment): rà **cả hai phía**, đừng chỉ đọc bộ lọc rồi kết luận an toàn.
- **Bộ lọc (backend):** là allowlist thẻ/thuộc tính (Jsoup `Safelist`, DOMPurify cấu hình chặt) hay danh sách cấm? Danh sách cấm hầu như luôn sót. Thử các vector hay bị bỏ: `<iframe srcdoc="...">` lồng (srcdoc là HTML mã hóa thực thể nên bộ lọc quét `<script>` không thấy, và srcdoc không phải thuộc tính URL), `<svg><script>`, `<math>`, `<base href>`, `<meta http-equiv=refresh>`, `<object>/<embed>`, `style` có `url(javascript:)`/`expression()`, thuộc tính `on*` trên thẻ lạ. Nếu bộ lọc chỉ chặn scheme nguy hiểm trên vài thuộc tính (`href/src/action`), nó bỏ sót `srcdoc` và `formaction`.
- **Nơi render (frontend):** liệt kê mọi `dangerouslySetInnerHTML`, `v-html`, `innerHTML`/`outerHTML`/`insertAdjacentHTML`, `document.write`, và `<iframe srcDoc>`. Với iframe xem trước nội dung do người dùng kiểm soát, bắt buộc có `sandbox` **không** kèm `allow-scripts` (và không `allow-scripts allow-same-origin` cùng lúc). Một iframe `srcDoc` không `sandbox` = script chạy cùng origin ứng dụng.
- **Chéo người dùng:** người render có khác người soạn không (tác giả soạn → người duyệt/admin mở xem trước)? Nếu có, mức độ cao hơn self-XSS. Chuỗi khai thác mạnh: XSS trong origin đọc token ở endpoint session (xem nhóm "Token lộ ra trình duyệt") → chiếm phiên nạn nhân.
- **Thư viện form/khảo sát/rich-text/markdown bên thứ ba** (SurveyJS, Formily, một số editor) render HTML do người dùng nhập **thô** trừ khi sanitizer được bật. Nhiều thư viện chỉ sanitize khi **DOMPurify được nạp** (ví dụ SurveyJS dùng DOMPurify nếu có, nếu không thì render raw). Kiểm: (1) thư viện có widget HTML/`html`-question/`allowHtmlInTitles`/markdown không; (2) DOMPurify có thật sự nằm trong cây phụ thuộc và được đăng ký không — `grep -ri dompurify`, xem deps của package nội bộ bọc thư viện; (3) cùng component render đó có dùng cho **trang công khai** (khách hàng cuối), không chỉ màn admin không — nếu có thì bán kính ảnh hưởng gồm cả người ngoài. Đừng cho rằng "nền tảng khảo sát/CMS tự sanitize".
- **Chạy thử, đừng chỉ đọc:** dựng payload tối thiểu (`<img src=x onerror=alert(document.domain)>`, `<iframe srcdoc=...>`, `type:"html"`) và xác nhận bằng PoC cục bộ hoặc trên môi trường test. Đây là nhóm lỗi điển hình bị bỏ sót vì "đọc thấy có sanitizer/nền tảng lo" mà chưa chạy thử.

## Dữ liệu và cấu hình
- Lộ dữ liệu nhạy cảm: API trả về secret, mật khẩu hoặc API key (kể cả dạng "mã hóa" nhưng có key đoán được).
- Mật mã yếu: IV cố định, không có MAC, ECB, key rỗng hoặc mặc định, key suy ra từ dữ liệu công khai.
- Hardcoded secret, API key, credential: **chỉ báo cáo khi liên quan tới production** hoặc có khả năng ảnh hưởng production. Bỏ qua môi trường development, staging, testing, local, mock/demo. Nếu không chắc thuộc môi trường nào, ghi rõ mức độ chắc chắn và lý do.
- Misconfiguration production: CORS (lưu ý cách merge mảng cấu hình), dev exception page, swagger, header bảo mật, endpoint debug hoặc xóa cache để ẩn danh.
- Log hoặc thông báo lỗi làm lộ token, mật khẩu, stack trace.
- Upload/download: kiểm tra extension và nội dung, ghi đè file của người khác, file được phục vụ không cần xác thực, Content-Type.
- Thiếu rate limit ở endpoint nhạy cảm (login, SSO, refresh, OTP, export, form công khai). Kiểm tra cả **cách lấy key**: `X-Forwarded-For[0]` do client tự gửi; bộ đếm in-memory theo pod; khi vượt giới hạn số key thì có xóa cửa sổ còn hiệu lực không.
- Open redirect: short link, `returnUrl`, `redirect_uri`, QR. Kiểm tra cả đường tạo link (ai được tạo, có allowlist host không) lẫn đường redirect.
- Tích hợp bên thứ ba: tin tưởng phản hồi hoặc token từ bên ngoài mà không xác thực; webhook không ký.
