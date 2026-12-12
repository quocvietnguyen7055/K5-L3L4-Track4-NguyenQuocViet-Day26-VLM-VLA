# Báo cáo Day 26 · Nhánh AV · Giám sát VLM/VLA

- Họ tên theo tên kho: Nguyen Quoc Viet
- MSSV: `2A202603556`
- Repo: https://github.com/quocvietnguyen7055/K5-L3L4-Track4-NguyenQuocViet-Day26-VLM-VLA
- Nhánh chính: AV.

> Các số liệu là kết quả **mô phỏng**, được sinh bằng MSSV `2A202603556` và seed cá nhân tương ứng. Mỗi số trung bình dựa trên 5 seed, trừ khi ghi khác.

## 0. Dự đoán và kết quả

| TN | Dự đoán trước khi chạy | Kết quả eval | Nhận xét |
|---|---|---|---|
| A | Giảm tau tăng takeover và có thể giảm va chạm; cổng bất đồng không phát hiện lỗi confident. | Chọn tau=0,6. Eval 5/5, không va chạm, 6,2 takeover/lần. AUROC unsure 0,83; confident 0,33. | Đúng về giới hạn cổng bất đồng. |
| B | Guard làn/TTC chặn lỗi confident; TTC thấp hơn giảm takeover nhưng có thể bỏ sót rủi ro. | Chọn guard lane. Eval 5/5, không va chạm, 6,2 takeover/lần; guard none đạt 2/5 và có 3 va chạm trên tuning. | Guard theo traffic cảm nhận phát hiện lỗi tự tin mà tau không thấy. |
| C | Khi độ trễ vượt 1,5 giây, cổng stale tăng thời gian người lái giữ quyền. | Ở 2 giây, cổng bật đạt 5/5, không va chạm, takeover 1,0/lần, takeover_frac 96%; cổng tắt đạt 4/5 và có 1 va chạm. | Đúng; an toàn tăng cùng với thời gian người lái nắm quyền gần như toàn bộ lượt. |
| E | Replan sau takeover lúc đông xe giảm reject so với resume. | Lúc bận: replan 7,0 takeover/lần và 1,0 reject; resume 12,2 takeover/lần và 6,6 reject. Cả hai đạt 5/5, không va chạm. | Đúng trong tập seed này; kế hoạch cũ bị guard từ chối lặp lại. |

## 1. Bất định và guard (TN A, B)

| Thiết lập chọn trên tuning | Tuning tới đích/5 | Va chạm | Eval tới đích/5 | Va chạm | Takeover/lần eval |
|---|---:|---:|---:|---:|---:|
| TN A, tau=0,6 | 5 | 0 | 5 | 0 | 6,2 |
| TN B, guard lane | 5 | 0 | 5 | 0 | 6,2 |

| Cổng bất định | AUROC |
|---|---:|
| Tất cả lỗi | 0,53 |
| Lỗi unsure | 0,83 |
| Lỗi confident | 0,33 |

AUROC lỗi unsure cao vì các mẫu được tiêm bất đồng. Lỗi confident có mẫu đồng thuận nhưng hành động sai, nên tau không thể phát hiện chỉ qua biểu quyết. Guard lane kiểm tra tính hợp lý theo xe được cảm nhận và có thể bắt loại lỗi này. Kết quả lựa chọn dựa trên seed tuning; eval chỉ dùng để báo cáo.

- tau được chọn: 0,6. Trên 5 seed eval: tới đích 5/5, va chạm 0/5, takeover/lần 6,2.
- guard được chọn: lane. Trên 5 seed eval: tới đích 5/5, va chạm 0/5, takeover/lần 6,2.

## 2. Độ trễ và cổng tuổi quan sát (TN C)

Mỗi ô ghi tới đích/va chạm/timeout trên 5 seed eval; takeover là trung bình mỗi lượt.

| Độ trễ | Cổng tắt | Cổng bật |
|---|---|---|
| 0,25 giây | 5/0/0; 7,4 takeover | 5/0/0; 7,4 takeover |
| 0,5 giây | 5/0/0; 6,6 takeover | 5/0/0; 6,6 takeover |
| 1 giây | 5/0/0; 4,0 takeover | 5/0/0; 14,4 takeover |
| 2 giây | 4/1/0; 3,0 takeover | 5/0/0; 1,0 takeover |

Cổng stale 1,5 giây bắt đầu đổi kết quả tại độ trễ 1 giây: số lượt tới đích giữ nguyên nhưng takeover tăng từ 4,0 lên 14,4/lần và takeover_frac từ 27% lên 84%. Ở 2 giây, cổng loại đề xuất cũ; tỷ lệ người lái cầm quyền tăng từ 34% lên 96%, đồng thời eval chuyển từ 4/5 với một va chạm sang 5/5 không va chạm. Thời gian tới đích trung bình tăng từ 50,29 lên 56,91 giây. Với độ trễ 0,25–0,5 giây, quan sát chưa quá cũ nên cổng không đổi kết quả.

## 3. Trao quyền và dữ liệu (TN E)

Trung bình trên 5 seed eval; takeover ép kéo dài 2 giây.

TN E eval:

| lúc ép | handback | kết quả | takeover/lần | reject sau hand-back |
|---|---|---|---:|---:|
| không ép | replan | 5/5 tới đích, 0 va chạm, 0 timeout | 6,6 | 0,8 |
| bận | replan | 5/5 tới đích, 0 va chạm, 0 timeout | 7,0 | 1,0 |
| bận | resume | 5/5 tới đích, 0 va chạm, 0 timeout | 12,2 | 6,6 |
| vắng | replan | 5/5 tới đích, 0 va chạm, 0 timeout | 6,8 | 0,4 |
| vắng | resume | 5/5 tới đích, 0 va chạm, 0 timeout | 12,2 | 6,4 |

So sánh eval lúc bận, replan có takeover/lần 7,0 và reject sau hand-back 1,0; resume lần lượt 12,2 và 6,6. Đối chứng không ép với replan là 6,6 takeover/lần và 0,8 reject. Resume tiếp tục kế hoạch cũ nên guard có thể từ chối lặp lại khi tình huống đã đổi. Takeover ít hơn không tự chứng minh an toàn hơn; cần xét cả va chạm và tiến độ.

`frames.csv` có 980 khung, gồm 369 khung người lái và 7 đoạn trên seed tuning đầu, điều kiện bận + replan. Nhãn `authority`, `is_takeover`, `segment_id` giúp tách đoạn takeover để phân tích hoặc huấn luyện. Nhãn phản ánh expert script trong mô phỏng, không phải hành vi con người thật.

## 4. Giới hạn mô phỏng

1. ToyVLM đọc traffic mô phỏng rồi tiêm lỗi; AUROC không chứng minh năng lực của VLM thật.
2. Người lái là expert script, không có phản xạ, mệt mỏi hay sai sót như con người.
3. Cảm biến có nhiễu và dropout đơn giản; xe khác chạy theo kịch bản, không phản ứng như giao thông thật.
4. Độ trễ được đặt trước, không đo trên phần cứng hay mạng thực tế.

## 5. Bonus

- **Fallback:** trên tuning, lane + fallback đạt 4/5 với 1 va chạm; lane_ttc4.5 đạt 4/5, không va chạm và 1 timeout. Fallback loại takeover người lái nhưng không bảo đảm an toàn ở mọi guard.
- **Cửa sổ nhãn D:** W=0,5 giây: precision 0,17, recall 0,37; W=1: 0,15/0,53; W=2: 0,10/0,69; W=3: 0,07/0,69. Cửa sổ dài bắt nhiều lỗi hơn nhưng tăng nhãn dương tính giả.
- **Jerk F:** trên tuning, jerk cực đại trung bình quanh đổi quyền giảm từ 138,69 m/s³ khi không blend xuống 30,38 m/s³ với blend 0,5 giây. Jerk ngoài vùng đổi quyền gần như giữ nguyên: 11,39 so với 10,74 m/s³. Có 66 lần đổi quyền khi không blend, 67 khi blend; không cấu hình nào va chạm trong 5 seed này.

## Ghi nhận hỗ trợ

Codex hỗ trợ triển khai TODO, chạy kiểm tra, thực hiện thí nghiệm và tổng hợp kết quả tự sinh vào báo cáo. Thí nghiệm dùng MSSV cá nhân `2A202603556`.
