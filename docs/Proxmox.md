# Import VM Proxmox tùy chọn

Không có lệnh nào trong pipeline truy cập Proxmox. Chỉ thực hiện các bước sau khi chính bạn quyết định tạo VM mới. Chưa kiểm thử helper trên host Proxmox thực tế.

Tùy chọn tự tải firmware và import VM: [trình cài Full Cone trong fork Corgei/ProxmoxVE](https://github.com/Corgei/ProxmoxVE/blob/feature/openwrt-fullcone-installer/docs/OpenWrt-FullCone.md). Firmware hiện public, không cần token. Phần dưới dành cho helper import từ file đã tải thủ công.

1. Tải release. Đối chiếu tag, commit và `build-manifest.json`; lấy SHA256 của đúng image từ `sha256sums` qua nguồn tin cậy. Checksum phát hiện hỏng/nhầm file, không phải chữ ký độc lập chống tài khoản release bị xâm phạm.
2. Chuyển image BIOS và helper đã review sang host. Không chuyển GitHub token. Ví dụ bên dưới dùng VMID và storage minh họa; chọn ID trống và storage có `images` trên host của bạn.
3. Preview (chưa tạo VM):

```bash
bash proxmox-import.sh 900 local-lvm openwrt-x86-64-generic-ext4-combined.img.gz SHA256_64_KY_TU
```

4. Sau khi review, thêm `--execute` trước VMID để tạo VM mới. Helper xác minh SHA256/gzip, kiểm tra ID toàn cluster và storage, import raw disk vào SeaBIOS VM; không thêm NIC, không bật onboot, không start. Nếu lỗi giữa chừng, giữ VM/disk để kiểm tra, không tự xóa tài nguyên. Chỉ xóa đúng VM thử nghiệm sau khi xác minh ID và disk của nó trong Proxmox.
5. Tự gắn NIC LAN/WAN vào hai bridge/VLAN thử nghiệm cách ly. Kiểm tra MAC→ethX từ console trước khi cấu hình. Không giả định eth0/eth1 luôn tương ứng thứ tự NIC; không gắn vào LAN production có DHCP đang chạy. Image OpenWrt có cấu hình mặc định và root chưa đặt mật khẩu; đặt mật khẩu trước khi mở truy cập mạng.
6. Boot bằng console, xác minh interface, IP, DHCP và đường quản trị. EFI image dành cho cách import thủ công OVMF với EFI disk/Secure Boot phù hợp; helper hiện chỉ nhận BIOS để tránh tự đoán các tùy chọn đó. Không dùng image BIOS cho OVMF hoặc EFI cho SeaBIOS.

Helper không resize disk: rootfs ext4 mặc định build 512 MiB. Muốn mở rộng, backup trước rồi làm theo hướng dẫn x86 disk expansion chính thức OpenWrt; tăng virtual disk một mình không tăng filesystem. Không có cơ chế tự cài từ URL hoặc `curl | bash`.
