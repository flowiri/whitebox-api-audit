# offsec-skills

Marketplace Claude Code nội bộ (repo `flowiri/offsec-skills`, trước là `whitebox-api-audit`), chứa plugin `offsec-skills` gồm:
- skill `whitebox-api-audit` – quy trình whitebox audit source API, báo cáo tiếng Việt (CWE, mô tả, khắc phục, greybox test, vị trí code);
- skill `website-crawler` – trace mọi API của web app bằng thao tác UI thật trong Chrome đã đăng nhập (Claude in Chrome), gắn mỗi API với UI flow, xuất API inventory Excel, danh sách `METHOD /path` và bảng chia việc;
- agent `audit-verifier` – subagent phản biện kết luận ở Bước 5 của `whitebox-api-audit`.

Repo nên để **private**. Không đưa dữ liệu của dự án đã audit (tên hệ thống, đường dẫn, endpoint, báo cáo, file inventory) vào repo.

## Cấu trúc

```
.claude-plugin/marketplace.json          khai báo marketplace "offsec-skills"
plugins/offsec-skills/
  .claude-plugin/plugin.json             tên + version của plugin
  agents/audit-verifier.md               subagent (Claude Code)
  skills/whitebox-api-audit/             skill; tự chứa được, có bản copy agents/audit-verifier.md
  skills/website-crawler/                skill; references/ (playbook UI, định dạng Excel)
                                         + scripts/build_inventory.py (cần Python + openpyxl)
scripts/install.ps1                      cài ở cấp user + bật auto-update
scripts/check-before-push.ps1            kiểm tra trước khi push
.githooks/pre-push                       hook gọi script trên
CHANGELOG.md
```

## Cài đặt (người dùng)

Cách nhanh nhất: chạy trong PowerShell (cài ở cấp user, dùng cho mọi dự án, **bật sẵn auto-update**):

```powershell
irm https://raw.githubusercontent.com/flowiri/offsec-skills/main/scripts/install.ps1 | iex
```

Hoặc cài tay trong `claude` ở terminal:

```
/plugin marketplace add flowiri/offsec-skills
/plugin install offsec-skills@offsec-skills
```

rồi vào `/plugin` → **Marketplaces** → `offsec-skills` và bật **auto-update** (marketplace bên thứ ba mặc định tắt).

Auto-update là cài đặt phía người dùng: repo (marketplace.json) không tự bật được. Nó nằm ở trường `autoUpdate` của marketplace trong settings, ví dụ `~/.claude/settings.json`:

```json
"extraKnownMarketplaces": {
  "offsec-skills": {
    "source": { "source": "github", "repo": "flowiri/offsec-skills" },
    "autoUpdate": true
  }
}
```

Khi `autoUpdate` được đặt trong file settings, giao diện `/plugin` không đổi được nữa; muốn tắt thì sửa file đó.

- Repo private: máy phải truy cập được GitHub (`gh auth login` hoặc git credential manager). Để auto-update chạy nền, đặt `GITHUB_TOKEN` trong biến môi trường.
- Cập nhật thủ công: `/plugin marketplace update offsec-skills`.
- Gọi skill: `/offsec-skills:whitebox-api-audit` hoặc `/offsec-skills:website-crawler`, hoặc chỉ cần yêu cầu "audit source trong <thư mục>" / "trace API của menu X trên <URL>".
- `website-crawler` cần extension Claude in Chrome đã kết nối và Python có `openpyxl` (`pip install openpyxl`).

### Chuyển từ bản cũ (marketplace `whitebox-api-audit`, trước 2.0.0)

Marketplace và plugin đã đổi tên thành `offsec-skills`, nên bản cũ không tự cập nhật sang. Gỡ bản cũ rồi cài lại:

```
/plugin uninstall whitebox-api-audit@whitebox-api-audit
/plugin marketplace remove whitebox-api-audit
```

rồi chạy lại lệnh cài ở trên. Nếu đã thêm `whitebox-api-audit` vào `extraKnownMarketplaces`/`enabledPlugins` trong settings, đổi khóa sang `offsec-skills`.

### Gợi ý cài cho cả team của một dự án

Thêm vào `.claude/settings.json` của repo dự án:

```json
{
  "extraKnownMarketplaces": {
    "offsec-skills": {
      "source": { "source": "github", "repo": "flowiri/offsec-skills" },
      "autoUpdate": true
    }
  },
  "enabledPlugins": { "offsec-skills@offsec-skills": true }
}
```

### claude.ai / Claude Desktop (không đồng bộ GitHub)

Chạy `scripts\check-before-push.ps1 -BuildZip`, rồi upload `dist\whitebox-api-audit-<version>.zip` và/hoặc `dist\website-crawler-<version>.zip` ở Settings → Capabilities → Skills. Mỗi version mới phải upload lại.

## Phát hành bản mới (người bảo trì)

Chạy một lần sau khi clone:

```powershell
git config core.hooksPath .githooks
```

Tạo `.denylist.txt` ở gốc repo (đã .gitignore), mỗi dòng một từ khóa không được lọt vào repo: tên khách hàng, domain, tên dự án.

Mỗi lần sửa:
1. Sửa file trong `plugins/offsec-skills/`. Nếu sửa `audit-verifier.md`, copy sang **cả hai** chỗ (`agents/` và `skills/whitebox-api-audit/agents/`).
2. Tăng `version` trong `plugins/offsec-skills/.claude-plugin/plugin.json` (client dựa vào version để biết có bản mới) và ghi `CHANGELOG.md`.
3. Commit và push. Hook `pre-push` chạy `scripts/check-before-push.ps1` và chặn push nếu:
   - JSON hỏng, hoặc một `SKILL.md` có BOM hay thiếu frontmatter;
   - hai bản `audit-verifier.md` lệch nhau;
   - có từ khóa trong `.denylist.txt`, hoặc có chuỗi giống secret;
   - `plugins/` đổi so với `origin/main` mà version chưa tăng.

Kiểm tra cấu trúc plugin: `claude plugin validate .`
