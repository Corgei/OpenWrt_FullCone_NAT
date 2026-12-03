# Thành phần upstream

Firmware và patches giữ license/copyright của từng tác giả. OpenWrt: https://github.com/openwrt/openwrt/tree/main/LICENSES, cùng thông tin PKG_LICENSE trong source và feeds. SONiC integration: https://github.com/mufeng05/openwrt-sonic-fullcone; xem header từng patch và license của kernel/userspace được sửa. Không gán một license chung mới cho các patch đó.

Helper Proxmox trong repo được viết riêng, tham khảo trình tự lệnh từ Community Scripts (MIT, https://github.com/community-scripts/ProxmoxVE/blob/main/LICENSE), không sao chép vm-core hay chức năng tương tác của script upstream.

Khi phân phối binary cho người khác, cung cấp corresponding source, patch, config và build instructions theo license áp dụng. Lock/manifest trỏ đến nguồn ghim nhưng URL upstream có thể biến mất; nên lưu source archive/feed mirrors và các nghĩa vụ license trước khi phân phối rộng. Chủ sở hữu đã chọn chuyển repository từ private sang public ngày 03/12/2026.
