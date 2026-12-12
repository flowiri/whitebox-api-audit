# Chạy thử các điểm ra quyết định bảo mật

Mục đích: biến việc "đọc thấy hợp lý" thành "đã chạy thử với input cụ thể". Phần lớn lỗi bypass phân quyền chỉ lộ ra khi kết hợp code với dữ liệu, hoặc khi thử một biến thể input mà người viết code không nghĩ tới.

## 1. Mô phỏng logic dựa trên dữ liệu

Áp dụng khi quyết định = code + dữ liệu: bảng rule của proxy/gateway, route map, policy file, seed permission, allowlist.

1. **Sao chép đúng logic.** Đọc hàm so khớp và chép lại từng điều kiện: cách so prefix (theo segment hay theo ký tự), cách so suffix/contains, việc trim hay không trim, cách đếm segment, so sánh có phân biệt hoa/thường không, và **thứ tự ưu tiên khi nhiều rule cùng khớp** (gồm cả tính ổn định của sort: LINQ `OrderBy` ổn định, nên khi bằng nhau thì giữ thứ tự trong config).
2. **Mỗi rule là một test case, với nhiều hình dạng path.** Từ mỗi rule, sinh ra **mọi** hình dạng path mà rule đó có thể đang nhắm tới, không chỉ một mẫu. Ví dụ với rule chỉ có prefix + suffix và không ràng buộc số segment, thử cả:
   - suffix nằm **ngay sau** prefix (`<prefix><suffix>`);
   - có một segment id ở giữa;
   - có nhiều segment ở giữa;
   - chỉ có prefix.

   Nếu rule có ràng buộc số segment thì thử đúng số đó, cộng thêm ±1. Thay `{id}` bằng giá trị giả. Chạy hàm quyết định với từng path và từng method của rule.

   Lý do: generator chỉ sinh một hình dạng (ví dụ luôn chèn id) sẽ không bao giờ chạm tới các trường hợp rule chồng lên nhau ở dạng path ngắn nhất. Đó chính là chỗ lỗi ưu tiên rule hay nằm.
3. **Báo cáo 3 loại sai lệch:**
   - **Sai thứ tự ưu tiên:** rule thắng khác rule gốc và mang quyền khác (thường là quyền thấp hơn).
   - **Rơi vào nhánh mặc định:** biến thể path không khớp rule nào. Nếu mặc định là cho qua thì đó là bypass.
   - **Bất nhất giữa các resource cùng loại:** resource A có rule hoặc quyền cho method X, resource B cùng kiểu thì không; seed có Create/Update/Lock nhưng không có Delete; một endpoint chi tiết dùng quyền của module khác.
4. **Lọc nhiễu.** Path tự sinh có thể không phải endpoint thật. Chỉ báo cáo những path khớp với route có thật (theo controller, frontend, tài liệu hoặc ý định rõ ràng của rule).



## 2. Biến thể input cần thử

**Path** (so sánh với cách backend thực sự route):
- dấu `/` ở cuối; `//` ở giữa; chữ hoa/thường;
- percent-encoding (`%2F`, `%2e`, mã hóa hai lần); `;param` (matrix param trong Java); `/.` và `/..`;
- path rỗng, hoặc chỉ có prefix;
- tham số query trùng tên.

**Method:** method không có trong rule (PATCH, HEAD, OPTIONS); header override (`X-HTTP-Method-Override`).

**Danh tính:** ẩn danh; token hợp lệ của user không có quyền; token của user bị khóa hoặc đã logout; token của user thuộc tenant khác; token phát hành cho audience khác.

**Dữ liệu:** ID của người khác; giá trị biên (0, âm, null, mảng rỗng); trường thừa (mass assignment).

## 3. Hành vi framework đã biết

Những hành vi dưới đây dùng để **kết luận luôn**, không cần đưa vào mục "cần xác minh":
- ASP.NET Core endpoint routing: không phân biệt hoa/thường; bỏ qua `/` ở cuối. `PathString.StartsWithSegments` so khớp theo segment. `Request.Path` đã được decode, trừ `%2F`.
- Spring MVC: từ 6.x trailing slash match tắt mặc định, nhưng trước đó thì bật (kiểm tra version). Spring Security `antMatchers`/`requestMatchers`: rule nào khai báo trước thì thắng.
- Express: mặc định không strict, nên `/x/` khớp `/x`.
- Spring Security 6 / Spring Boot 3.2+ (và Boot 4): `requestMatchers` dùng PathPattern, không match `/` cuối; `StrictHttpFirewall` mặc định chặn `;`, `%2F`, `%5C`, `//`, `/./`, `/../` và ký tự không in được, nên các biến thể này trả 400 trước khi tới matcher.
- Next.js App Router catch-all `[...path]`: mỗi segment được `decodeURIComponent` **một lần**; `.`/`..`/`%2e%2e` đứng riêng đã bị chuẩn hóa trước handler, nhưng `%252e` (thành `%2e`) và `..%2f` (thành `../` trong một segment) thì không. Nếu handler ghép `path.join('/')` vào URL rồi gọi `fetch`/`new URL()`, WHATWG URL sẽ chuẩn hóa `%2e`/`..` lần nữa → guard so trên segment bị bypass. Kiểm tra bằng script, đừng đoán (xem `scripts/examples/proxy-path-normalization-sim.mjs`).
- WHATWG URL (`new URL`, `fetch`/undici): coi `%2e` và `%2e%2e` là dot-segment và xóa chúng; không decode `%2f`.
- Mảng trong config .NET (`appsettings.{env}.json`) được merge theo chỉ số, không thay thế toàn bộ mảng.
- YARP / nginx `proxy_pass`: kiểm tra cấu hình transform để biết path được forward nguyên văn hay bị viết lại.

Nếu không chắc một hành vi đã đổi theo version hay chưa, kiểm tra version trong `.csproj`, `pom.xml` hoặc `package.json`.

## 4. Ghi kết quả

Lưu vào `audit-work/03-exercise.md` cho mỗi điểm ra quyết định:
- tên và vị trí trong code;
- cách mô phỏng (script hay lần theo thủ công);
- bảng input → kết quả;
- danh sách sai lệch, mỗi sai lệch là một ứng viên finding;
- danh sách kết luận "an toàn", kèm input đã thử.

Danh sách kết luận "an toàn" sẽ được gửi cho `audit-verifier` ở Bước 5.

