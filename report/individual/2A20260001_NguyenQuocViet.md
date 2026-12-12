# Báo cáo Day 26 · Nhánh AV · Giám sát VLM/VLA

- Họ tên theo tên kho: Nguyen Quoc Viet
- MSSV dùng sinh seed: `2A20260001` (mã ví dụ trong tài liệu; cần thay bằng MSSV thật trước khi nộp cá nhân).
- Repo: https://github.com/quocvietnguyen7055/K5-L3L4-Track4-NguyenQuocViet-Day26-VLM-VLA
- Nhánh chính: AV.

> Các số liệu là kết quả **mô phỏng**. Do workspace không có MSSV cá nhân, lượt chạy dùng mã ví dụ `2A20260001`; seed và kết quả vì thế không đại diện cho MSSV thật của người nộp.

## 0. Dự đoán và kết quả

| TN | Dự đoán trước khi chạy | Kết quả eval | Nhận xét |
|---|---|---|---|
| A | Giảm tau tăng takeover và có thể giảm va chạm; cổng bất đồng không phát hiện lỗi confident. | Chọn tau=0,6. Eval 5/5, 0 va chạm, 7,2 takeover/lần. AUROC unsure 0,92; confident 0,35. | Đúng về giới hạn của tín hiệu bất đồng; quan hệ tau và va chạm không đơn điệu trên các seed hữu hạn. |
| B | Guard làn/TTC chặn lỗi confident; TTC thấp hơn giảm takeover nhưng có thể bỏ sót rủi ro. | Chọn guard lane. Eval 5/5, 0 va chạm, 6,6 takeover/lần; guard none 3/5 và 2 va chạm. | Kiểm tra theo traffic cảm nhận bắt được lỗi tự tin mà tau không thấy. |
| C | Khi latency vượt 1,5 giây, cổng stale tăng thời gian người lái giữ quyền. | Latency 2 giây, cổng bật 5/5, 0 va chạm, takeover 1,0/lần, takeover_frac 96%; cổng tắt 4/5 và 1 va chạm. | Đúng; cải thiện kết quả nhưng trao người lái quyền trong gần như toàn bộ lượt. |
| E | Replan sau takeover lúc đông xe giảm reject so với resume. | Lúc bận: replan 8,8 takeover/lần và 2,0 reject; resume 14,0 và 8,0. Cả hai 5/5, không va chạm. | Đúng trong tập seed này; kế hoạch cũ bị guard từ chối lặp lại. |

## 1. Bất định và guard (TN A, B)

| Thiết lập chọn trên tuning | Tuning tới đích/5 | Va chạm | Eval tới đích/5 | Va chạm | Takeover/lần eval |
|---|---:|---:|---:|---:|---:|
| TN A, tau=0,6 | 5 | 0 | 5 | 0 | 7,2 |
| TN B, guard lane | 5 | 0 | 5 | 0 | 6,6 |

| Cổng bất định | AUROC |
|---|---:|
| Tất cả lỗi | 0,57 |
| Lỗi unsure | 0,92 |
| Lỗi confident | 0,35 |

AUROC cao của lỗi unsure đến từ các mẫu bất đồng. Lỗi confident có các mẫu đồng thuận nhưng hành động sai nên tau không thể nhận biết chỉ từ biểu quyết. Guard lane kiểm tra tính hợp lý theo xe được cảm nhận, vì vậy bắt được một số lỗi confident. Trên tuning, guard none đạt 3/5 với 2 va chạm, còn lane đạt 5/5 và không va chạm.

- tau được chọn: 0,6. Trên 5 seed eval: tới đích 5/5, va chạm 0/5, takeover/lần 7,2.
- guard được chọn: lane. Trên 5 seed eval: tới đích 5/5, va chạm 0/5, takeover/lần 6,6.

## 2. Độ trễ và cổng tuổi quan sát (TN C)

Mỗi ô ghi tới đích/va chạm/timeout trên 5 seed eval; takeover là trung bình mỗi lượt.

| Độ trễ | Cổng tắt | Cổng bật |
|---|---|---|
| 0,25 giây | 5/0/0; 7,6 takeover | 5/0/0; 7,6 takeover |
| 0,5 giây | 5/0/0; 7,2 takeover | 5/0/0; 7,2 takeover |
| 1 giây | 4/1/0; 4,0 takeover | 4/0/1; 16,4 takeover |
| 2 giây | 4/1/0; 2,0 takeover | 5/0/0; 1,0 takeover |

Cổng stale 1,5 giây bắt đầu đổi kết quả ở latency 1 giây: loại proposal cũ làm giảm va chạm nhưng tăng takeover. Ở 2 giây, tỷ lệ người lái cầm quyền tăng từ 20% lên 96%; thời gian tới đích trung bình tăng từ 48,66 lên 56,93 giây. Với latency 0,25–0,5 giây, quan sát chưa quá cũ nên cổng không đổi kết quả.

## 3. Trao quyền và dữ liệu (TN E)

Trung bình trên 5 seed eval; takeover ép kéo dài 2 giây.

TN E eval:

| lúc ép | handback | kết quả | takeover/lần | reject sau hand-back |
|---|---|---|---:|---:|
| không ép | replan | 5/5 tới đích, 0 va chạm, 0 timeout | 7,2 | 1,6 |
| bận | replan | 5/5 tới đích, 0 va chạm, 0 timeout | 8,8 | 2,0 |
| bận | resume | 5/5 tới đích, 0 va chạm, 0 timeout | 14,0 | 8,0 |
| vắng | replan | 5/5 tới đích, 0 va chạm, 0 timeout | 8,6 | 1,6 |
| vắng | resume | 5/5 tới đích, 0 va chạm, 0 timeout | 13,2 | 7,0 |

So sánh eval lúc bận, replan có takeover/lần 8,8 và reject sau hand-back 2,0; resume lần lượt 14,0 và 8,0. Đối chứng không ép với replan là 7,2 takeover/lần và 1,6 reject. Resume giữ kế hoạch cũ nên guard có thể từ chối lặp lại khi tình huống đã đổi. Số takeover thấp hơn không tự chứng minh an toàn hơn; cần xét va chạm và tiến độ.

`frames.csv` có 987 khung, gồm 338 khung người lái và 6 đoạn trên seed tuning đầu ở điều kiện bận + replan. `authority`, `is_takeover`, `segment_id` giúp tách đoạn takeover cho phân tích hoặc huấn luyện. Nhãn phản ánh expert script và môi trường mô phỏng, không phải hành vi con người thật.

## 4. Giới hạn mô phỏng

1. ToyVLM đọc traffic mô phỏng rồi tiêm lỗi; AUROC không chứng minh năng lực của VLM thật.
2. Người lái là expert script, không có phản xạ, mệt mỏi hay sai sót như con người.
3. Cảm biến có nhiễu/dropout đơn giản; xe khác chạy theo kịch bản và không phản ứng với xe ego như giao thông thật.
4. Độ trễ được đặt trước, không đo trên phần cứng hay mạng thật.

## 5. Bonus

- **Fallback:** trên tuning, lane + fallback đạt 4/5 với 1 va chạm; lane_ttc3 và lane_ttc4.5 đạt 5/5, không va chạm. Fallback giảm takeover nhưng không bảo đảm an toàn ở mọi guard.
- **Cửa sổ nhãn D:** W=0,5 giây: precision 0,19, recall 0,37; W=1: 0,19/0,46; W=2: 0,12/0,49; W=3: 0,10/0,58. Cửa sổ dài bắt được nhiều lỗi hơn nhưng tăng nhãn dương tính giả.
- **Jerk F:** trên tuning, jerk cực đại trung bình quanh đổi quyền giảm từ 131,79 m/s³ khi không blend xuống 29,24 m/s³ với blend 0,5 giây. Jerk ngoài vùng đổi quyền gần như giữ nguyên: 10,71 so với 10,72 m/s³. Có 43 lần đổi quyền và 1 va chạm ở mỗi cấu hình.

## Ghi nhận hỗ trợ

Codex hỗ trợ triển khai TODO, chạy kiểm tra, thực hiện thí nghiệm và tổng hợp kết quả tự sinh vào báo cáo. MSSV thật chưa được cung cấp; mã seed ví dụ cần được thay trước khi dùng làm bài nộp cá nhân.
