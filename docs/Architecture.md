# Thiết kế và nguồn

Đối chiếu ngày 2026-12-02:

- OpenWrt công bố stable **25.12.6** tại https://downloads.openwrt.org/.versions.json. Commit `64900e756efa667774214f9c6b17c113222e01f7`; target x86 dùng kernel 6.12. Feeds của tag này đã ghim bằng `^commit`.
- SONiC integration tại https://github.com/mufeng05/openwrt-sonic-fullcone, commit ban đầu `f87ac2a95b77270af9180a16590cc548617336a1`. Theo upstream, các patch dùng cho kernel 6.6/6.12/6.18. Đây là tuyên bố tương thích upstream, không phải kết quả thử nghiệm của repository này.
- Script upstream `add_sonic_fullcone.sh` clone master và có thể bỏ qua component thiếu. Pipeline không thực thi script đó: stage đúng bốn kernel patch 984–987, libnftnl 001, nftables 002–003, Firewall4 001 và LuCI 001 đã kiểm tra SHA256. Không thêm fw3/iptables userspace vì scope dùng Firewall4. Kernel patch 985 đi cùng bộ upstream.
- `PKG_FIXUP:=autoreconf` cho libnftnl theo workaround upstream vì patch thay đổi Makefile.am. Nếu Makefile upstream đã có PKG_FIXUP khác, pipeline dừng để review.
- VirtIO NET/BLK/SCSI/PCI được bật built-in trong kernel config x86/64 25.12.6; không chọn các tên kmod VirtIO không tồn tại. Pipeline kiểm tra cả config target trước build và config kernel đã compile trước đóng gói. nftables-json có build directory lồng theo BUILD_VARIANT; kiểm tra source theo đúng đường dẫn OpenWrt package.mk.
- LuCI dùng cơ chế patch của `luci.mk`/OpenWrt Build/Prepare; kernel và các package dùng patch series của OpenWrt. Pipeline kiểm tra source đã chuẩn bị sau compile, nội dung package manifest và image. Fuzz/reject hoặc cấu hình bắt buộc bị drop sẽ chặn release.

Nguồn Community Scripts đã xem: https://community-scripts.org/scripts/openwrt-vm và https://github.com/community-scripts/ProxmoxVE/blob/main/vm/openwrt-vm.sh. Script này load helper trực tuyến, lấy image từ mirror, import disk, boot rồi gửi lệnh UCI qua console, sau đó gắn NIC. Repository này dùng helper độc lập với các lệnh `qm create` / `qm disk import` / `qm set` tương tự; không fork/chạy script trực tuyến, không gọi telemetry/helper của Community Scripts, không sửa mạng guest tự động. Kiểm tra SHA256 thay cho chỉ kiểm tra kích thước tải về. VM tạo ra luôn tắt và không có NIC.

Daily discovery theo dõi master và toàn bộ Git tags SONiC. Release GitHub thay đổi asset/ghi chú nhưng không đổi tag/source không làm thay đổi firmware, nên không rebuild cho các thay đổi đó. Không theo dõi dự án SONiC NOS hoặc sonic-net trực tiếp; maintainer mufeng05 là upstream tích hợp patch được yêu cầu.

## Giới hạn bảo đảm

Pinning xác định source/patch; không bảo đảm source upstream không có lỗi. Không chép patch từ phiên bản gần giống khi apply thất bại. Stable mới dùng kernel khác ngoài allowlist sẽ dừng. Không có kiểm tra NAT từ Internet tự động; cần hai endpoint ngoài NAT và VM test như Validation.md. LuCI rendering và boot EFI/BIOS cũng cần thử thực tế.

GitHub Actions dùng runner được cập nhật và apt không ghim phiên bản; manifest ghi môi trường, config và commit. Muốn reproducibility bit-for-bit cần thêm build container digest, nguồn package mirror và kiểm tra hash giữa hai build độc lập. Không khẳng định đã đạt mức đó.
