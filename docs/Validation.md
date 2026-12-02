# Kiểm tra trước production

## Kiểm tra tự động

Validate workflow kiểm tra Python, shell syntax, ShellCheck và các trường hợp từ chối feed trôi nổi, thiếu patch, drop Firewall4. Firmware workflow xác minh commit/feeds/patch SHA256, kernel allowlist, defconfig, build thật và source markers/package manifest/image assets. Chỉ stage file patch không được ghi nhận là apply thành công.

## Trong VM thử nghiệm

- Xác minh BIOS boot (và EFI riêng nếu dùng), console, VirtIO disk/NIC, LuCI login. Đặt mật khẩu root. Giữ đường console và VM cũ để rollback.
- Vào Network → Firewall: bật Fullcone NAT global gate và Fullcone NAT trên **đúng WAN zone** đã bật masquerading. Ban đầu giới hạn `fullcone_proto` về UDP trong Advanced Settings. Không bật trên zone LAN hoặc tất cả zone theo chỉ số UCI. Review `uci show firewall` trước khi Apply.
- Kiểm tra `fw4 check`, `fw4 print`, `nft list ruleset`: có biểu thức fullcone đúng protocol/zone, không có lỗi service. Tắt gate rồi kiểm tra rules trở lại bình thường; LuCI phải giữ được giá trị sau reload/reboot.
- Dùng một UDP socket trên LAN gửi đến hai endpoint Internet độc lập; ghi nhận cùng external IP:port (EIM). Khi mapping còn sống, endpoint thứ ba chưa liên lạc thử gửi vào IP:port đó và xác nhận LAN nhận được (EIF). Kiểm tra mapping timeout, nhiều client, concurrent flows và hành vi khi tắt gate. Chỉ một kết quả STUN “Open NAT” không đủ xác nhận tất cả các tính chất.
- Tắt flow offloading trong phép thử đầu, sau đó kiểm tra riêng nếu cần bật. Kiểm tra VPN, port forwards và tải nhiều kết nối theo nhu cầu thực tế.

Full Cone ở VM không loại bỏ CGNAT hoặc NAT hạn chế trên modem phía trước. Kiểm tra NAT nhiều tầng riêng. Chỉ ghi “runtime tested” khi lưu được bằng chứng về phiên bản, sơ đồ test, packet traces đã loại dữ liệu nhạy cảm và kết quả.
