Firmware OpenWrt stable x86/64 với SONiC Full Cone NAT, Firewall4 và LuCI.

Đã qua compile và kiểm tra đóng gói. **Chưa xác minh boot VM, LuCI runtime hoặc hành vi Full Cone NAT từ Internet.** Vì vậy bản tự động là prerelease.

Xem sources.lock.json và build-manifest.json để biết commit/patch chính xác. Xác minh sha256sums trước khi import. Helper Proxmox chỉ nhận BIOS image, mặc định preview, chỉ tạo VM tắt không có NIC khi dùng --execute. Đọc documentation.tar.gz trước khi cài, bật Full Cone hoặc cập nhật. Không có tự động cài vào production.
