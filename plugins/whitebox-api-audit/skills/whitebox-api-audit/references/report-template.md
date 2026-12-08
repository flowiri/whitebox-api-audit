# Template báo cáo

## Cấu trúc tổng thể

```
# Whitebox Security Audit – <tên dự án>
- Source / phạm vi / phần không có source
## Tổng hợp            (bảng: #, tên, mức độ)
## 1. <finding> ...     (sắp theo mức độ, rồi theo khả năng khai thác)
## Ngoài scope          (chỉ khi có scope)
## Cần xác minh thêm
## Các nhóm đã rà soát nhưng chưa phát hiện vấn đề rõ ràng
```

## Template cho mỗi finding

### [Tên lỗ hổng]

1. **CWE-ID + CWE Name** – ví dụ: CWE-862 – Missing Authorization.
2. **Mô tả (tiếng Việt)** – bản chất vấn đề, điều kiện khai thác, tác động bảo mật, rủi ro nghiệp vụ. Không chèn code vào phần này.
3. **Cách khắc phục (tiếng Việt)** – cụ thể, thực tế, phù hợp với kiến trúc hiện tại. Ưu tiên khắc phục ở backend, middleware, service layer, database constraint hoặc policy layer.
4. **Cách test greybox (nếu có)** – điều kiện chuẩn bị; tài khoản/role cần dùng; API hoặc chức năng; cách gửi request; kết quả khi còn lỗi (vulnerable); kết quả mong đợi sau khi sửa (expected).
5. **Vị trí chi tiết** – đường dẫn file, class/module, method, dòng code; frontend/backend liên quan.

Với finding Injection/SQL Injection, bổ sung:
- **Source:** endpoint, HTTP method, tham số người dùng kiểm soát.
- **Propagation:** controller → service → rest/internal client → internal API → repository.
- **Sink:** vị trí build SQL, native query hoặc query builder.
- **Loại injection:** WHERE/value, ORDER BY, dynamic column/table, hoặc loại khác.
- **Vì sao parameter binding không bảo vệ được:** input được dùng làm identifier hay biểu thức SQL thay vì value.
- **Cơ chế còn thiếu:** whitelist field sort, validate identifier, hoặc custom QueryBuilder append chuỗi trực tiếp.

## Kiểm tra chất lượng trước khi chốt

Với từng finding, kiểm tra:
- Có bằng chứng rõ ràng trong source không?
- Khai thác được từ greybox/API không?
- Có tác động thực tế không?
- Có phụ thuộc hoàn toàn vào frontend không?
- Có thể là hành vi có chủ đích theo tài liệu không?
- Có trùng với finding khác không? Lưu ý: hai **cơ chế** bypass khác nhau thì không tính là trùng.
- Có nằm trong scope không? Nếu ngoài scope thì chuyển xuống mục Ngoài scope, không xóa.

Với nhóm Injection, kiểm tra thêm:
- Đã rà ORDER BY, GROUP BY, dynamic column/table chưa?
- Có `sort`, `Pageable`, `Sort`, `getProperty()`, `field`, `column`, `orderBy` đi vào SQL builder không?
- Có service nào forward input sang service nội bộ rồi service đó mới build SQL không?
- Repository có whitelist field sort không, hay chỉ đổi format (camelCase → snake_case)?
- `NamedParameterJdbcTemplate` có còn phần identifier bị nối chuỗi không?
- Taint flow đã được trace đầy đủ từ endpoint tới sink chưa?

Với các điểm ra quyết định (Bước 2–3), kiểm tra thêm:
- Mỗi kết luận "an toàn" đã ghi rõ input nào được thử chưa?
- Mỗi nhánh so khớp đã được thử với biến thể path chưa?
- Mục "cần xác minh" có chứa thứ gì kết luận được bằng hành vi framework đã biết không?

## Mục "Cần xác minh thêm"

Mỗi mục ghi rõ: điều đang nghi ngờ, thông tin còn thiếu (ví dụ source downstream, giá trị config production, stored procedure) và cách xác minh.

## Mục "Nhóm đã rà nhưng chưa thấy vấn đề"

Mỗi nhóm ghi ngắn gọn: đã rà ở đâu và đã thử input hoặc biến thể nào.
