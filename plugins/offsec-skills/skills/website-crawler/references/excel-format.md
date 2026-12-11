# Định dạng API inventory

`scripts/build_inventory.py` dựng file theo định dạng này từ một file JSON. Sửa JSON rồi chạy lại script, không sửa tay file Excel.

## JSON đầu vào

```json
{
  "meta": {
    "system": "Tên hệ thống – phạm vi menu",
    "host": "app.example.com",
    "role": "Admin (user01)",
    "info": [["Phương pháp", "..."], ["Luồng đã chạy", "..."]]
  },
  "apis": [
    {
      "menu": "Khảo sát",
      "screen": "Danh sách › Tạo mới",
      "method": "POST",
      "path": "/api/v1/surveys",
      "component": "survey-service",
      "params": "Body: {name, categoryId}",
      "flow": "Danh sách > 'Tạo mới' > nhập tên > 'Tạo'",
      "http": "201",
      "note": "Ghi chú",
      "source": "called",
      "skip_reason": ""
    }
  ],
  "test_data": [
    {"type": "Khảo sát", "name": "<tiền tố> survey 01", "id": "uuid",
     "status": "ĐÃ XÓA", "note": "", "remaining": false}
  ]
}
```

- `source`: `called` (đã gọi, có request bắt được), `js` (chỉ thấy trong bundle), `skip` (có trên UI nhưng cố ý không gọi; bắt buộc `skip_reason`).
- `method` có thể ghép `GET/PUT` khi cùng path, cùng thao tác. Danh sách `METHOD /path` sẽ tách ra.
- `path` không bắt đầu bằng `/` (ví dụ "chưa xác định") thì giữ trong Excel nhưng bỏ khỏi danh sách `METHOD /path`.
- `remaining: true` = dữ liệu test còn tồn tại (tô vàng).
- `component` để trống thì script đoán từ segment thứ 3 của path.

## Workbook

Sheet theo thứ tự:
1. **Phương pháp & Ghi chú** – 2 cột khóa/nội dung (A=26, B=140): Hệ thống, Môi trường, các mục `meta.info`, Màu sắc, Thống kê (tự tính).
2. **Phân công** – chỉ có khi `--people N`: Phần, Người phụ trách, Phạm vi (Menu › Màn hình), Số dòng, Đã gọi, Cố ý không gọi, API không trùng, Sheet chi tiết; dòng Tổng; dòng "Nguyên tắc chia".
3. **Tổng hợp API** – mọi dòng.
4. **Đã gọi + Cố ý không gọi** – bỏ JS-only.
5. Một sheet cho mỗi Menu (tên sheet ≤31 ký tự, bỏ ký tự cấm).
6. Một sheet cho mỗi phần phân công.
7. **Không khôi phục được** – các dòng `skip` kèm lý do.
8. **Dữ liệu test & Dọn dẹp**.

Bảng API có 11 cột: STT (6), Menu (22), Màn hình (menu con) (30), Host (28), API (60, dạng `METHOD /path`), Component (22), Method (9), UI Flow (46), Ghi chú (70, gộp "HTTP x. Tham số: …. note"), Nguồn xác minh (34), Vai trò (24).

Kiểu dáng:
- Header: chữ trắng đậm, nền `1F4E78`, cố định dòng 1, có autofilter, viền mảnh `BFBFBF`, căn trên + wrap.
- Dòng nhóm `Menu › Màn hình`: nền `D9E1F2` cả dòng, chữ đậm.
- Màu dòng theo nguồn: trắng = đã gọi; `FFF2CC` (vàng) = chỉ JS; `F8CBAD` (đỏ) = cố ý không gọi.

## Danh sách API

- `--api-list file.txt`: mỗi dòng `METHOD /path`, không host, không trùng, bỏ JS-only.
- `--api-list-xlsx file.xlsx`: 1 sheet, cột A tiêu đề "API", để copy.
- `--with-host`: đổi sang `https://{host}{path}` (một dòng mỗi path).
