# OpenWrt Full Cone NAT — x86/64

Build firmware từ **OpenWrt stable chính thức**, tích hợp [mufeng05/openwrt-sonic-fullcone](https://github.com/mufeng05/openwrt-sonic-fullcone) với kernel, libnftnl, nftables, Firewall4 và LuCI. Chỉ dành cho x86/64, gồm BIOS và EFI generic ext4 combined image. Đây là firmware tùy biến; build thành công chưa chứng minh VM boot hoặc hành vi NAT.

## Tải firmware

Vào **Releases**, chọn prerelease mới nhất đã build thành công. Tải image `*-x86-64-generic-ext4-combined.img.gz` (BIOS) hoặc `*-combined-efi.img.gz` (EFI), `sha256sums`, `sources.lock.json` và `build-manifest.json`. Repository đã được chủ sở hữu chuyển sang **public** ngày 03/12/2026; tải firmware không cần đăng nhập hoặc token GitHub.

Muốn tự tải image, kiểm tra checksum và import VM mới trên Proxmox, xem [trình cài trong fork Corgei/ProxmoxVE](https://github.com/Corgei/ProxmoxVE/blob/feature/openwrt-fullcone-installer/docs/OpenWrt-FullCone.md). Trình cài được ghim phiên bản, yêu cầu xác nhận trước tạo VM, không tự bật VM hoặc sửa mạng host. Script trong fork hiện nằm ở nhánh tích hợp/PR, chưa merge main.

Chỉ có release sau khi compile và các kiểm tra đóng gói thành công. Tất cả bản tự động được đánh dấu **prerelease** vì chưa có kiểm thử runtime. Không dùng `releases/latest`: GitHub thường loại prerelease khỏi endpoint đó.

## Tự động và build thủ công

- **Firmware** chạy hằng ngày lúc 04:17 giờ Việt Nam (lịch GitHub có thể trễ). Nó đọc `stable_version` từ OpenWrt, theo dõi SONiC master và thay đổi tags/releases tương ứng qua Git tags. Mỗi tổ hợp nguồn + commit pipeline có tag riêng; không ghi đè release.
- **Actions → Firmware → Run workflow**: mặc định build từ `sources.lock.json` đã commit. Bật `discover` để lấy stable và SONiC mới nhất; bật `rebuild` để chạy lại bản đã phát hành dưới dạng Actions artifact.
- Nguồn mới được resolve thành `candidate-lock.json` chứa commit đầy đủ, feeds và SHA256 từng patch trước khi build. Lock được lưu cả khi lỗi; lock thành công đi cùng release. Muốn đổi mặc định, review lock rồi commit nó vào `sources.lock.json`.
- Thay đổi pipeline, scripts, config hoặc lock trên main tự build lại từ lock đã commit.
- Không tự cập nhật firmware trên VM/router. Khi upstream không tương thích, workflow báo lỗi và giữ log; không phát hành image thay thế âm thầm.

## Build lại trên Linux

Ubuntu 24.04, ít nhất khoảng 50 GB trống, khuyến nghị 8 GB RAM; xem danh sách gói trong workflow. Dùng tài khoản thường, không build bằng root:

```bash
git clone https://github.com/Corgei/OpenWrt_FullCone_NAT.git
cd OpenWrt_FullCone_NAT
bash scripts/build.sh sources.lock.json
```

Thư mục `work/` phải chưa tồn tại. Muốn tái dựng bản release, checkout đúng `pipeline_commit` trong manifest và dùng lock từ release. Nguồn và patch được ghim; chưa cam kết image bit-for-bit giống nhau giữa các runner (apt packages, thời gian và môi trường build không được đóng băng hoàn toàn). Giữ source mirror và gói tải về nếu cần tái dựng dài hạn.

## Cài, cấu hình, cập nhật

Đọc [Proxmox](docs/Proxmox.md), [kiểm tra Full Cone](docs/Validation.md), [cập nhật và rollback](docs/Updates.md), [thiết kế và nguồn](docs/Architecture.md). Helper chỉ tạo **VM**, không tạo LXC; kernel của LXC thuộc host nên không thể nạp kernel OpenWrt đã patch theo cách này.

Full Cone mặc định **tắt**. Không có mật khẩu hoặc thông tin mạng nhà riêng trong firmware. Các thành phần upstream giữ license riêng; xem [THIRD_PARTY.md](THIRD_PARTY.md).
