---
name: website-crawler
description: Trace and inventory every API a web application calls by driving its real UI in the user's logged-in browser (Claude in Chrome), mapping each API to the UI flow that triggers it, then exporting a Vietnamese API inventory Excel (called / JS-only / intentionally-not-called, test-data cleanup, split work between testers) plus a "METHOD /path" list. Use this skill whenever the user asks to crawl, trace, enumerate or "liệt kê / bắt / trace API" of a website, menu or screen, map APIs to UI flows, build an API inventory or endpoint list for pentest scoping, or reformat / split such an inventory, even if they do not say "crawler".
---

# Website crawler – trace API qua UI

Mục tiêu: với phạm vi người dùng chỉ định (một nhóm menu, một màn hình, cả site), lập danh sách **mọi** API mà giao diện gọi, mỗi API gắn với **luồng UI** gây ra nó, và chứng minh bằng request bắt được. Kết quả là file Excel theo định dạng ở `references/excel-format.md` và danh sách `METHOD /path`.

Khác với đọc JS bundle, cách này cho endpoint, tham số và mã trạng thái **thực tế**. Bundle chỉ dùng để bổ sung những gì UI chưa kích hoạt được, và có thể ghi sai service hoặc path (đã gặp: bundle ghi một service nhưng UI thật gọi service khác).

## Bước 0 – Thỏa thuận trước khi bắt đầu

Hỏi hoặc xác nhận (nếu người dùng chưa nói):
- **URL và phạm vi**: những menu/màn hình nào. Phạm vi là cây menu, không phải "cả site" trừ khi người dùng nói vậy.
- **Trình duyệt**: dùng trình duyệt người dùng đã đăng nhập sẵn (Claude in Chrome). Nếu nhiều trình duyệt đang kết nối, hỏi chọn cái nào; không tự đăng nhập, không nhập mật khẩu.
- **Vai trò tài khoản**: ghi lại (Admin, Marketer…). Một số nút chỉ hiện với vai trò nhất định.
- **Tiền tố dữ liệu test**: mọi bản ghi tạo ra phải bắt đầu bằng tiền tố người dùng quy định (ví dụ `VSEC pentest`) để dễ lọc và xóa.
- **Nguyên tắc an toàn** (mặc định, áp dụng trừ khi người dùng nói khác):
  1. API có thể làm mất tính sẵn sàng hoặc tác động ra ngoài thì **chỉ liệt kê, không gọi**: gửi tin/email/SMS cho khách thật, sửa cấu hình dùng chung (theme, setting cấp BU), xóa hàng loạt dữ liệu của người khác, kích hoạt luồng gửi hàng loạt, tải/xuất dữ liệu thật của khách.
  2. Chỉ ghi/sửa/xóa trên bản ghi **tự tạo** có tiền tố test. Dữ liệu thật chỉ mở để xem.
  3. Cái gì xóa được thì xóa sau khi test để trả hiện trạng; cái gì không xóa được thì ghi vào sheet dọn dẹp.
  4. Tải file về máy cần xin phép từng lần.
  5. **Thao tác bằng UI thật** (chuột, bàn phím, `file_upload`), không click qua DOM/JS và không gọi API bằng `fetch` — click DOM có thể bỏ qua handler và làm thiếu request. `javascript_tool` chỉ dùng để **đọc** (ví dụ đọc nội dung bundle), không để kích hoạt hành động.

Khi người dùng sau đó yêu cầu chạy một API "nguy hiểm" để có bằng chứng, làm trên dữ liệu test với người nhận giả (email `@example.com`, danh sách tự tạo), và dừng ngay trước bước thực sự gửi ra ngoài trừ khi họ nói rõ là gửi.

## Bước 1 – Dựng cây màn hình

Mở trang, đọc sidebar/menu bằng `read_page`/`get_page_text`. Ghi cây `Menu › Màn hình › Màn hình con` (tab, dialog, drawer, form con). Đây sẽ là cột Menu / Màn hình trong Excel và là đơn vị để chia việc sau này.

## Bước 2 – Vòng lặp bắt request

Đọc `references/ui-capture-playbook.md` trước khi làm (mẹo thao tác select, datetime, upload file, tọa độ screenshot…).

Với **mỗi thao tác UI**:
1. `read_network_requests(urlPattern="/api/", clear=true)` để xóa log cũ.
2. Thực hiện đúng một thao tác bằng UI thật (click, gõ, chọn, upload, kéo).
3. Đợi 2–3 giây, đọc lại network log. Có request trễ thì đọc thêm lần nữa.
4. Ghi vào `ui_capture_log.md` trong thư mục làm việc: `Thao tác UI → METHOD /path?query (status)` kèm ID bản ghi test tạo ra.

Phải đi qua mọi trạng thái để thấy mọi nút: tạo bản ghi test, sửa, đổi trạng thái (bật/tắt, xuất bản, kích hoạt, tạm dừng, kết thúc, lưu trữ), lọc/tìm/phân trang, mở chi tiết, tab con. Một số API chỉ gọi được khi bản ghi ở đúng trạng thái (ví dụ "kết thúc" chỉ thành công khi đã "kích hoạt"; gọi trên bản nháp trả 409) — dựng trạng thái đó trên dữ liệu test thay vì kết luận "không gọi được".

Với nút bị vô hiệu: tìm điều kiện (thiếu trường bắt buộc, đang được dùng ở chỗ khác…) và thỏa mãn nó trên dữ liệu test.

## Bước 3 – Bổ sung từ JS bundle

Sau khi đi hết UI, đọc các chunk JS của trang (chỉ đọc) và tìm chuỗi path API (`/api/`, `fetch(`, `axios.`, template literal). Endpoint nào có trong bundle mà chưa bắt được:
- nếu tìm ra thao tác UI tương ứng và an toàn → quay lại Bước 2 để gọi thật;
- nếu UI có nút nhưng nguy hiểm → đánh dấu **cố ý không gọi** kèm lý do;
- nếu không thấy trên UI → đánh dấu **chỉ phát hiện trong JS**.

## Bước 4 – Dọn dẹp

Xóa/lưu trữ dữ liệu test theo thứ tự phụ thuộc (gỡ ảnh khỏi câu hỏi rồi mới xóa ảnh, tắt rồi mới lưu trữ…). Liệt kê những gì còn tồn tại và lý do (UI không có chức năng xóa, chỉ lưu trữ được…).

## Bước 5 – Xuất kết quả

1. Gom dữ liệu vào một file JSON theo schema trong `references/excel-format.md` (mỗi API: menu, screen, method, path, component, params, flow, http, note, source = `called` | `js` | `skip`, skip_reason; cộng test_data và meta).
   File mẫu: `scripts/examples/inventory.example.json`. Lưu JSON trong thư mục làm việc của người dùng (không trong thư mục skill) để chạy lại được khi bổ sung API.
2. Chạy `scripts/build_inventory.py` (đường dẫn tính từ thư mục skill này; cần `openpyxl`). Muốn danh sách có host thì thêm `--with-host`:

```
python scripts/build_inventory.py inventory.json API_Inventory.xlsx \
    --api-list API_List.txt --api-list-xlsx API_List.xlsx
```

   Thêm `--people 2 --names "Người 1,Người 2"` để chia việc (xem Bước 6). Trên Windows đặt `PYTHONIOENCODING=utf-8` nếu in tiếng Việt ra console.
3. Mở lại file vừa tạo để kiểm tra số dòng, màu, sheet. Nếu file đích đang mở trong Excel (PermissionError), lưu sang tên khác và báo người dùng.

Thống kê cần báo: tổng dòng, số đã gọi / chỉ JS / cố ý không gọi, số API không trùng (method + path) khi loại JS-only. Nói rõ khi số dòng trong danh sách `METHOD /path` khác số API (dòng có nhiều method được tách; chức năng chưa xác định endpoint bị bỏ).

## Bước 6 – Chia việc (khi được yêu cầu)

Chia theo **phần trọn vẹn** (cả mục sidebar; nếu lệch quá thì mới hạ xuống màn hình con), cân bằng số API. Mặc định chỉ đếm API đã gọi + cố ý không gọi (bỏ JS-only) trừ khi người dùng muốn khác. Script làm việc này với `--people N` (`--granularity menu|screen`); kiểm tra kết quả và giải thích lý do gom nhóm (cùng luồng nghiệp vụ). Khi thêm API mới làm lệch, chạy lại và báo phân công mới.

## Nguyên tắc chung

- **Bằng chứng là request bắt được.** Đừng đánh dấu "đã gọi" một API chỉ vì thấy nút; đừng tin path trong bundle hơn path bắt được.
- **Ghi lại thay đổi do người khác.** Môi trường dev có người khác cùng thao tác; nếu dữ liệu test bị đổi mà không phải do mình, ghi chú lại.
- **Không đưa dữ liệu dự án vào repo skill.** File inventory, log, ID thật chỉ nằm trong thư mục làm việc của người dùng.
- Kết thúc: đóng các tab đã mở, nói rõ cái gì chưa làm (API nguy hiểm chưa gọi, file chưa tải, dữ liệu còn lại).
