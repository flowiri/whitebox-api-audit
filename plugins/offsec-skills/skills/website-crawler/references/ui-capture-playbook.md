# Playbook thao tác UI khi bắt request

Kinh nghiệm thực tế khi lái trình duyệt bằng Claude in Chrome để trace API. Đọc trước Bước 2.

## Phiên trình duyệt

- Gọi `tabs_context_mcp` trước. Nếu nhiều trình duyệt kết nối, hỏi người dùng chọn (họ có thể tắt bớt cho còn một).
- Mở tab mới cho phiên làm việc, đóng tab khi xong. Không dùng lại tab ID của phiên trước.
- Ưu tiên `browser_batch` để gộp click/gõ/đợi/screenshot vào một lượt.
- Không bấm thứ gì sinh hộp thoại `alert/confirm` gốc của trình duyệt (treo extension). Dialog do app tự vẽ thì bình thường.

## Screenshot và tọa độ

- Tọa độ luôn theo **khung toàn phần** mà tool báo (`coordinate frame: 1512x758`), không theo pixel ảnh đã thu nhỏ. Khung này **có thể đổi** giữa các lần (cửa sổ resize, thanh cuộn): sau khi bố cục đổi, chụp lại rồi mới click.
- Dùng `scale: 0.6` cho screenshot thường để tiết kiệm; dùng `zoom` vào vùng nhỏ để đọc chữ/lỗi validation.
- Screenshot timeout hoặc ra trang trắng: trang vẫn có thể sống. Kiểm bằng `get_page_text`/`find` trước khi kết luận lỗi.
- Phần tử ngoài màn hình: `find` để lấy `ref`, rồi `computer{action:"scroll_to", ref}`.

## Nhập liệu

- **`<select>` gốc**: popup không hiện trong screenshot. Click vào select (mở popup) → `ArrowDown` ×n → `Enter`. Hoặc khi select đang focus và **đóng**, mỗi `ArrowDown` đổi giá trị ngay và bắn `change` — tiện để duyệt lần lượt các option và đọc thông báo validation sau mỗi lần. Đọc danh sách option bằng `read_page(ref_id=<select>)`.
- **`datetime-local`** (Chrome, locale en-US): click vào đoạn tháng, gõ `MMDD`, gõ `YYYY` riêng (gõ liền dễ tràn năm 6 chữ số), `ArrowRight` sang giờ, gõ `hhmm` + `A`/`P`. Chụp lại để kiểm.
- **Gõ tiếng Việt** vào ô tìm kiếm có thể bị IME làm sai; dùng chuỗi ASCII khi tìm.
- **Ô tìm kiếm gõ-tới-đâu-gọi-tới-đó**: mỗi phím một request, request cũ bị abort. Chỉ ghi request cuối (status 200) vào log, ghi chú hành vi abort.
- **Upload file**: không click nút "Chọn file" (mở hộp thoại hệ điều hành). Dùng `find` lấy `ref` của `file-input` rồi `file_upload(paths=[...])`. File test tự tạo trong thư mục tạm riêng; dữ liệu giả (email `@example.com`, tên có tiền tố test).

## Đọc network

- `read_network_requests(urlPattern="/api/", clear=true)` trước mỗi thao tác; đọc lại sau 2–3 giây. Lần gọi đầu tiên chỉ bắt đầu theo dõi — request trước đó không có.
- Request lỗi mạng (`ERR_ABORTED`) vẫn là bằng chứng endpoint tồn tại; ghi status thật của request thành công.
- Ghi đủ query (`bu`, `surveyId`, `page`, `q`…) và header đặc biệt nếu thấy trong code (If-Match, X-Request-Id, header mã hóa body).

## Các mẫu hành vi hay gặp

- **Tạo lười**: đối tượng cha chỉ được lưu khi lưu đối tượng con đầu tiên (ví dụ form "Tiếp tục" chỉ chạy client-side; `POST` cha + `POST` con cùng lúc khi "Lưu nhóm"). Ghi đúng thao tác gây ra request.
- **Ràng buộc trạng thái**: hành động chỉ hợp lệ ở trạng thái nhất định (kết thúc cần đã kích hoạt; xóa cần đã gỡ khỏi chỗ dùng; cấp mã cần hạn dùng). 409/400 là bằng chứng endpoint; thử lại sau khi dựng đúng trạng thái.
- **Xóa mềm / ẩn**: "Ẩn khỏi danh sách" có thể là `DELETE` trả `archived`. Kiểm có đường hiện lại không (menu ⋮ của bản ghi đã ẩn, trang chi tiết) trước khi khẳng định "không khôi phục được".
- **Nút đổi theo vai trò / trạng thái**: chụp menu ⋮ ở mỗi trạng thái (nháp, đang chạy, đã ẩn).
- **Validation phía client** chặn lưu (ví dụ mẫu nội dung thiếu biến bắt buộc): duyệt các lựa chọn đến khi hợp lệ; mỗi lần đổi có thể gọi API đọc chi tiết — ghi lại.

## Mẫu `ui_capture_log.md`

```
## <ngày> – <Menu › Màn hình> (vai trò <X>)
- <Thao tác UI> → METHOD /path?query (status) [ghi chú, ID test]
- KHÔNG bấm: <nút> – <lý do>
```
