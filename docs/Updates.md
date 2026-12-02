# Cập nhật và rollback

1. Giữ image/manifest/lock đã biết chạy tốt. Backup cấu hình OpenWrt và tạo backup đầy đủ VM bằng Proxmox (disk + cấu hình), kiểm tra nơi lưu và khả năng restore. Bảo vệ backup có secrets; không commit hoặc upload chúng vào repo/log Actions.
2. Tạo VM thử nghiệm mới từ release mới, cách ly NIC. Kiểm tra boot, LuCI, rules và Full Cone như Validation.md. Đọc release notes OpenWrt và SONiC diff giữa hai commit.
3. Khi quyết định chuyển, lập cửa sổ bảo trì, giữ console, tắt VM router cũ trước khi đưa IP/MAC/DHCP tương đương của VM mới vào mạng. Không để hai router có cùng IP/DHCP hoạt động đồng thời. Áp dụng cấu hình có chọn lọc; major release có thể không tương thích backup cũ.
4. Nếu có lỗi, ngắt NIC/tắt VM mới, restore hoặc bật VM cũ với disk/config cũ, nối đúng bridge/VLAN rồi kiểm tra LAN, DNS, WAN. Chỉ khôi phục sau khi kiểm tra VMID và không để trùng router. Không dựa vào sysupgrade giữ config làm kế hoạch rollback duy nhất.

Không tự cài kmod/kernel từ kho stock lên image custom: ABI/hash kernel có thể khác dù cùng phiên bản OpenWrt. Rebuild firmware với gói cần thêm hoặc giữ đúng package artifacts của chính build. Không bật attended sysupgrade để thay firmware custom bằng stock. Để cập nhật an toàn, ưu tiên thay VM theo quy trình trên; sysupgrade x86 cần kiểm tra layout/partition và backup riêng trước.
