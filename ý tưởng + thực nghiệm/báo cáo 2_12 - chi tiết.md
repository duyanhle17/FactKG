# Tập đối chứng: khi entity vẫn có đường nối, cả P2 lẫn FEVER đều nhận câu sai là đúng

**Báo cáo 2/12/2026, bản chi tiết** (các việc làm từ 25/11 đến 1/12). Bản ngắn để đọc trong buổi họp: [báo cáo 2_12.md](báo%20cáo%202_12.md). Báo cáo trước: [báo cáo 25_11.md](báo%20cáo%2025_11.md).

Tuần này chạy bốn việc:

1. Train lại FEVER và P2 với scheduler đúng.
2. Thêm seed 43 và 44 cho P2.
3. **K5:** che tên quan hệ trong bridge.
4. **K2–K3:** dựng tập đối chứng gồm các claim **sai nhưng vẫn có đường nối**, rồi cho FEVER và P2 làm bài.

Kết quả quan trọng nhất là K3. Trên 222 claim đối chứng, **P2 chỉ đúng 39,6%** và **FEVER đúng 51,8%**. Theo ngưỡng đặt trước, kết quả này nghiêng về **H1: model chủ yếu dựa vào việc có đường nối**. Kết quả còn **tạm thời** cho tới khi người chấm xong nhãn của tập đối chứng (mục 5.4).

## Mạch thí nghiệm (đọc nhanh)

Mỗi bước trả lời một câu hỏi. Kết quả của bước trước sinh ra câu hỏi của bước sau.

**1. P0: tái lập FEVER** (BERT, đầu vào là các quan hệ one-hop quanh entity của claim)
- *Mục đích:* có baseline đúng như paper FEVER 2026.
- *Kết quả:* test **92,60%** (paper báo 92,68%). Multi-hop yếu nhất, chỉ 80,68%.
- *→ Câu hỏi tiếp:* multi-hop sai vì đầu vào thiếu đường nối giữa các entity?

**2. P1, P2: thêm bridge** (đường nối 2–3 bước giữa các entity) vào đầu vào. P1 không train lại; P2 train lại.
- *Mục đích:* xem bổ sung đường nối có cứu được multi-hop không.
- *Kết quả:* P2 đạt test **95,34%**, multi-hop 93,60% (+12,9 điểm).
- *→ Câu hỏi tiếp:* P2 tăng điểm vì **đọc quan hệ** trên bridge, hay chỉ vì **thấy các entity có nối**?

**3. K1: luật một bit "có nối trong ≤ 2 bước ⇒ True"** (không dùng model)
- *Mục đích:* nếu chỉ cần "có nối" mà đã đạt điểm như P2, thì điểm của P2 không chứng minh được khả năng suy luận.
- *Kết quả:* FEVER cộng luật đạt **95,16%**, ngang P2 (p = 0,48). Nguyên nhân: FactKG tạo claim False bằng cách thay entity bằng một entity nằm ngoài 4 bước, nên claim False gần như không bao giờ có đường nối.
- *→ Câu hỏi tiếp:* trước khi kết luận, phải loại trừ khả năng kết quả của P2 là do lỗi code hoặc do may mắn với seed.

**4. Sửa scheduler và thêm seed** (mục 1–2)
- *Mục đích:* kiểm tra xem khoảng cách P2–FEVER có phải do lỗi LR hay do seed không.
- *Kết quả:* sau khi sửa, P2 vẫn hơn FEVER **+1,77** (p = 9e-9), nhưng điểm không tăng. Seed làm điểm dao động khoảng ±0,7.
- *→ Câu hỏi tiếp:* P2 hơn FEVER là thật. Vậy P2 đang dùng thông tin gì trong bridge?

**5. K5: che tên quan hệ trong bridge** (mục 3)
- *Mục đích:* nếu che tên quan hệ mà điểm không đổi, thì P2 chỉ nhìn "có nối".
- *Kết quả:* điểm giảm 4–8, nên P2 **có** dùng tên quan hệ. Nhưng chỉ để **bác bỏ đường nối vô nghĩa**; với claim True, chỉ cần có nối là đủ.
- *→ Câu hỏi tiếp:* nếu đường nối **trông hợp lý nhưng claim vẫn sai** thì sao? FactKG gần như không có loại claim này.

**6. K2: dựng tập đối chứng** (mục 4)
- *Mục đích:* tạo đúng loại claim FactKG còn thiếu: **sai nhưng vẫn có đường nối**. Ví dụ *"Hans Hansen was born on March 8th, 1970"*, trong khi đó là ngày ông **mất**.
- *Kết quả:* nguồn multi-hop không dùng được, vì claim multi-hop giấu entity ở giữa nên đồ thị không chứng minh được claim sai. Chuyển sang claim one-hop và conjunction thì dựng được **222 claim**. Nhãn đã được Claude lọc và đang chờ người chấm.
- *→ Câu hỏi tiếp:* cho FEVER và P2 làm bài trên tập này.

**7. K3: FEVER và P2 trên tập đối chứng** (mục 5)
- *Mục đích:* phép thử quyết định, theo ngưỡng đặt trước. P2 ≤ 60% thì kết luận P2 dựa vào kết nối (H1); ≥ 85% thì kết luận P2 đọc quan hệ (H2).
- *Kết quả (tạm thời):* P2 **39,6%**, FEVER **51,8%**. Khi entity nối thẳng với nhau, cả hai chỉ còn khoảng **15%**. Như vậy kết quả nghiêng về **H1**: model train trên FactKG chấp nhận claim sai khi entity có đường nối.
- *→ Tiếp theo:* (a) người chấm xác nhận nhãn của tập đối chứng; (b) **phần 3 của paper**: train thêm với claim False có đường nối, rồi đo lại trên cả FactKG gốc lẫn tập đối chứng.

## Tóm tắt

| # | Nội dung | Kết quả | Trạng thái |
|---|---|---|---|
| 1 | Train lại với scheduler đúng (seed 57) | P2 vẫn hơn FEVER **+1,77** test (p = 9e-9), nhưng sửa scheduler **không** làm điểm tăng: P2 94,67 so với 95,34 | Xong |
| 2 | Seed của P2 (code cũ) | Seed 57: 95,34; seed 43: 94,88; seed 44: 94,77. **Trung bình 95,00 ± 0,31**, thấp hơn HYBRID (95,16). Seed 57 tốt hơn hẳn hai seed còn lại | Xong |
| 3 | K5: che tên quan hệ trong bridge | Multi-hop dev giảm 4–8 điểm, nên P2 **có** dùng tên quan hệ, chủ yếu để bác bỏ đường nối vô nghĩa | Xong (chỉ dùng dev) |
| 4 | K2: tập đối chứng 222 claim (sai nhưng có đường nối) | Nguồn multi-hop không dùng được. Đổi sang nguồn one-hop và conjunction, đạt 222 claim sau khi lọc | Chờ người chấm 100 claim |
| 5 | K3: FEVER và P2 trên tập đối chứng | **P2 39,6%** [31,4; 48,0], **FEVER 51,8%** [43,4; 60,1]. Khi entity nối thẳng: P2 17,6%, FEVER 13,7% | **Tạm thời** |

(Khoảng trong ngoặc vuông là khoảng tin cậy 95%, bootstrap theo fact.)

## 1. Chạy lại với scheduler đúng

Báo cáo 25/11 (mục 2) phát hiện code gốc chỉ gọi `scheduler.step()` mỗi epoch một lần, nên LR gần như bằng 0. Bản sửa ([`patch_train_scheduler.py`](../fever2026_bridge/patch_train_scheduler.py), bật bằng `SCHED_FIX=1` trong [`run_p2.sh`](../fever2026_bridge/run_p2.sh)) cập nhật LR sau mỗi batch; ngoài ra giữ nguyên mọi thứ. Cấu hình: FP32, batch 4, LR 5e-6, tối đa 10 epoch, dừng sớm khi dev không tăng 3 epoch, lấy checkpoint có dev tốt nhất, seed 57. Kết quả lưu ở `fever2026_bridge/results_20261128_fix_s57/`.

**Test (9.041 claim):**

| Model | Epoch tốt nhất | Dev | One-hop | Multi-hop | Conjunction | Existence | Negation | **Test** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| FEVER, scheduler cũ | 10 | 90,06 | 95,51 | 80,68 | 97,13 | 97,36 | 91,63 | 92,60 |
| FEVER, scheduler đúng | 4 | 89,64 | 96,13 | 81,64 | 96,55 | 97,59 | 92,62 | **92,90** |
| P2, scheduler cũ, seed 57 | 10 | 94,92 | 97,34 | 93,60 | 96,58 | 97,24 | 90,79 | 95,34 |
| P2, scheduler cũ, seed 43 | 10 | 94,36 | 95,56 | 94,50 | 95,73 | 95,98 | 91,70 | 94,88 |
| P2, scheduler đúng, seed 57 | 1 | 94,29 | 96,19 | 94,02 | 95,11 | 97,01 | 90,79 | **94,67** |
| HYBRID (FEVER cũ + luật kết nối) | — | 94,99 | 95,61 | 93,81 | 96,61 | 97,36 | 91,55 | 95,16 |

**Diễn biến dev với scheduler đúng (acc / loss):**

| Epoch | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|
| P2 | **94,29** / 0,157 | 94,28 / 0,189 | 93,16 / 0,257 | dừng | | |
| FEVER | 89,19 / 0,299 | 89,29 / 0,400 | 89,53 / 0,451 | **89,64** / 0,477 | 88,63 / 0,535 | 88,17 / 0,702 |

**So sánh từng claim (McNemar chính xác, test).** "Sửa" nghĩa là dùng scheduler đúng.

| A vs B | Chỉ A đúng | Chỉ B đúng | p |
|---|---:|---:|---:|
| P2 sửa vs FEVER sửa | 466 | 306 | **9e-9** (multi-hop: 290 vs 58) |
| P2 sửa vs P2 cũ, seed 57 | 169 | 230 | 0,003 |
| HYBRID vs P2 sửa | 322 | 278 | 0,079 |

Tách theo nhóm, P2 sửa so với FEVER sửa: multi-hop **+12,38** (p = 3e-38), conjunction −1,43 (p = 0,002), negation −1,83 (p = 0,04).

**Rút ra:**

1. **Lỗi scheduler không tạo ra khoảng cách giữa P2 và FEVER.** Khi cùng dùng scheduler đúng, P2 vẫn hơn FEVER, và phần tăng nằm ở multi-hop.
2. **Báo cáo 25/11 dự đoán sai một ý.** Sửa scheduler không làm model tốt lên. Cả hai model overfit sau 1–4 epoch, nên LR nhỏ do lỗi có thể đã vô tình đóng vai trò regularization. Cần sửa câu "mọi model đều train chưa đủ" thành: *số tuyệt đối dao động khoảng ±0,7 điểm theo cách đặt LR và seed*.
3. **HYBRID (95,16), không cần train, vẫn cao hơn P2 sửa (94,67),** dù chưa có ý nghĩa thống kê.
4. **P2 có cái giá phải trả** ở conjunction và negation, và paper cần nêu rõ điểm này.

## 2. Seed của P2

| Seed | Nơi chạy | Test | Ghi chú |
|---|---|---:|---|
| 57 | GPU, 16/11 | 95,34 | |
| 43 | GPU-03, 24–25/11 | 94,88 | Chạy chung GPU nên mất 14,5 giờ. Kết quả ở `fever2026_bridge/results_20261127_s43/` |
| 44 | GPU-03, 30/11–1/12 | 94,77 | Epoch tốt nhất là 10, dev 94,30. Kết quả ở `fever2026_bridge/results_20261201_s44/` |

**Ba seed, test** (script [`seeds_analyze.py`](../fever2026_bridge/results_20261201_s44/seeds_analyze.py), kết quả ở `seeds_summary.txt`):

| | One-hop | Multi-hop | Conjunction | Existence | Negation | **Overall** | Dev |
|---|---:|---:|---:|---:|---:|---:|---:|
| P2, trung bình ± độ lệch chuẩn (3 seed) | 96,34 ± 0,91 | 93,76 ± 0,68 | 96,23 ± 0,44 | 96,44 ± 0,70 | 90,97 ± 0,66 | **95,00 ± 0,31** | 94,53 ± 0,34 |
| HYBRID (FEVER + luật kết nối, không train) | 95,61 | 93,81 | 96,61 | 97,36 | 91,55 | **95,16** | 94,99 |

**McNemar trên test:**
- Seed 57 tốt hơn seed 43 (p = 0,025) và seed 44 (p = 0,003). Seed 43 và 44 không khác nhau (p = 0,63). Như vậy con số 95,34 là seed tốt nhất trong ba seed.
- HYBRID không khác P2 có ý nghĩa ở seed nào: p = 0,48 (57), 0,31 (43), 0,15 (44).
- Trên dev, HYBRID tốt hơn seed 43 (p = 0,006) và seed 44 (p = 0,002).
- Mọi seed P2 đều hơn FEVER có ý nghĩa (p < 1e-12).

**Kết luận:** con số nên báo cáo là **95,00 ± 0,31**, không phải 95,34. HYBRID không cần train mà đạt mức ngang hoặc hơn P2 trung bình.

### 2b. Ghép luật kết nối vào mọi checkpoint (1/12)

HYBRID(X) = giữ đáp án của model X, nhưng ở những claim có ≥ 2 entity, không có từ phủ định và chưa nối thẳng hết, thì thay bằng luật "có nối trong ≤ 2 bước ⇒ True". Không train lại. Trên test, luật thay model ở 5.483/9.041 claim. Script và kết quả: [`rule_on_checkpoints.py`](../fever2026_bridge/results_20261201_s44/rule_on_checkpoints.py), `rule_on_checkpoints.txt`.

| Model nền (test) | Model | + luật | Chênh | p | Trùng đáp án với luật | Khi khác luật: model đúng / luật đúng | "Có nối nhưng False" (n=79): model đúng |
|---|---:|---:|---:|---:|---:|---:|---:|
| FEVER seed 57 (= HYBRID cũ) | 92,60 | 95,16 | **+2,56** | 2e-20 | 88,5% | 199 / 430 | 53 |
| FEVER sửa LR, seed 57 | 92,90 | **95,39** | **+2,49** | 2e-19 | 88,5% | 203 / 428 | 61 |
| P2 seed 57 | 95,34 | 95,16 | −0,19 | 0,39 | 93,8% | 179 / 162 | 55 |
| P2 seed 43 | 94,88 | 94,96 | +0,08 | 0,76 | 93,0% | 189 / 196 | 53 |
| P2 seed 44 | 94,77 | 94,88 | +0,11 | 0,64 | 93,4% | 175 / 185 | 60 |
| P2 sửa LR, seed 57 | 94,67 | 95,03 | +0,37 | 0,11 | 92,5% | 189 / 222 | 62 |

Trên dev, xu hướng giống hệt: FEVER + luật tăng khoảng 5 điểm, P2 + luật tăng 0–0,5 điểm. P2 ba seed: 95,00 ± 0,31 → cộng luật 95,00 ± 0,14.

**Rút ra:**
1. Luật bổ sung cho FEVER đúng phần thông tin nó thiếu (đường nối giữa các entity), nên FEVER tăng mạnh. Còn P2 đã có phần thông tin này nhờ bridge, nên cộng luật không tăng thêm.
2. P2 không đơn thuần là luật: nó khác luật ở khoảng 350 claim. Nhưng ở những claim đó, P2 và luật đúng ngang nhau. Trên loại claim "có nối nhưng False", P2 không hơn FEVER bao nhiêu.
3. Kết hợp với K5 (mục 3): P2 **có** đọc tên quan hệ, nhưng để bác bỏ đường nối vô nghĩa, không phải để kiểm tra đường nối có khớp với quan hệ trong claim không.
4. FEVER sửa LR + luật đạt 95,39, cao hơn mọi seed của P2 mà không cần bridge.
5. FEVER mới có seed 57. Cần train FEVER seed 43 và 44 để HYBRID có trung bình ± độ lệch chuẩn.

## 3. K5: che tên quan hệ trong bridge

**Câu hỏi:** P2 tăng điểm vì (A) đọc chuỗi quan hệ, hay (B) chỉ cần thấy các entity có đường nối?

**Cách làm:** giữ nguyên model P2 đã train và chỉ sửa đầu vào lúc suy luận. Bridge `Apollo_12, crewMember, Alan_Bean, …` được đổi thành `Apollo_12, [REL], Alan_Bean, …`. Tổng cộng che 62.256 tên quan hệ trong 25.922 bridge của dev, chạy trên 3 model P2 và chỉ dùng dev. Ngưỡng đặt trước: multi-hop dev giảm dưới 3 điểm thì kết luận là (B). Code: [`mask_bridge_relations.py`](../fever2026_bridge/mask_bridge_relations.py); kết quả: `fever2026_bridge/results_20261130_k5/`.

| Multi-hop dev (FEVER: 77,36) | Đầy đủ | Che quan hệ | Bỏ bridge |
|---|---:|---:|---:|
| P2 seed 57, code cũ | 93,90 | 89,85 (**−4,05**) | 61,63 |
| P2 seed 43, code cũ | 93,02 | 87,34 (**−5,68**) | 64,53 |
| P2 seed 57, scheduler đúng | 93,50 | 85,54 (**−7,96**) | 64,30 |
| Riêng claim **True** (khoảng của 3 model) | 92,8–93,6 | **92,0–95,4** | 27–35 |
| Riêng claim **False** (khoảng của 3 model) | 92,4–95,1 | **78,7–85,4** | 95–98 |

- **Ngưỡng không đạt:** P2 **có** dùng tên quan hệ.
- **Với claim True,** chỉ cần có đường nối là đủ. **Với claim False,** tên quan hệ giúp P2 bác bỏ những đường nối vô nghĩa, ví dụ hai sân bay "nối" nhau qua "Asphalt".
- Khi che quan hệ, 78–100% các dự đoán bị thay đổi đều chuyển **sang True**. Như vậy model coi "có đường nối" là bằng chứng cho True.
- **Hạn chế:** lúc train, P2 chưa từng thấy token `[REL]`, nên các con số chỉ là ước lượng.

**Câu hỏi còn lại:** P2 bác bỏ được đường nối *vô nghĩa*, nhưng còn đường nối *trông hợp lý mà sai* thì sao? FactKG gần như không có loại claim này, nên mới cần K2.

## 4. K2: dựng tập đối chứng

### 4.1 Mục đích

Ta cần các claim **sai nhưng các entity vẫn có đường nối**. Với loại claim này, luật "có nối ⇒ True" luôn đoán sai, nên model chỉ đoán đúng được nếu thật sự đọc quan hệ. Ví dụ:

> Gốc (True, FactKG dev): *"Jamie Lawrence was born on March 8th, 1970."*
> Đối chứng (False): *"Hans Hansen was born on March 8th, 1970."* Hans Hansen (hoạ sĩ) sinh năm 1920 và **mất** ngày 8/3/1970, nên trên đồ thị người và ngày này nối thẳng với nhau qua `deathDate`.

Chỉ dùng claim của **dev**; test không bị đụng tới. Script: [`k2_build_contrast.py`](../fever2026_bridge/k2_build_contrast.py) (nguồn multi-hop), [`k2_build_contrast_named.py`](../fever2026_bridge/k2_build_contrast_named.py) (nguồn đang dùng). Cả hai chạy trên CPU của GPU-03, giới hạn RAM ở 15 GB để không ảnh hưởng job khác. Kết quả: `fever2026_bridge/results_20261130_k2/`.

### 4.2 Lần đầu: nguồn multi-hop (theo kế hoạch ban đầu) không dùng được

Kế hoạch ở báo cáo 25/11 là thay entity trong claim multi-hop True. Mình đã làm 5 phiên bản luật lọc. Ở mỗi phiên bản, Claude đọc 30–60 claim để ước tỷ lệ claim chắc chắn sai:

| Phiên bản | Thêm luật | Số cặp | Claim chắc chắn sai |
|---|---|---:|---:|
| v1 | cùng quan hệ cuối, vẫn nối trong 2 bước, sai theo đồ thị | 167 | khoảng 30% |
| v2 | loại quan hệ gần nghĩa, node trung gian quá lớn, entity khác loại | 127 | khoảng 53% |
| v3 | chỉ giữ khi nhóm "nhân chứng" nhỏ | 242 | khoảng 63% |
| v4 | loại entity nằm bên trong entity kia | 262 | khoảng 20% (lô 45 claim đầu) |
| v5 | chỉ giữ khi một phía là tập khép kín | 119 | khoảng 45% |

**Nguyên nhân gốc:** claim multi-hop của FactKG luôn giấu entity ở giữa. Ví dụ *"He was born in Moscow and played for FC Torpedo Moscow"*: "He" là ai thì không nói. Sau khi thay entity, claim thành *"có ai đó sinh ở Moscow và đá cho đội X"*. DBpedia thiếu nhiều người nên **không chứng minh được** câu này sai. Đây là giới hạn của chính loại claim multi-hop, không phải của các luật lọc.

### 4.3 Đổi nguồn: claim nêu rõ tên (one-hop và conjunction)

Claim one-hop và conjunction nêu rõ chủ thể, ví dụ *"Alan Bean was born in Wheeler, Texas"*. Với claim True có cạnh `a —r→ t`, ta thay `t` bằng `t'` thoả 7 điều kiện:

1. **Cùng vị trí:** `t'` cũng là đích của quan hệ `r` ở chỗ khác, và cùng loại với `t` (đo bằng Jaccard tập quan hệ ≥ 0,2).
2. **Vẫn nối:** ưu tiên `t'` nối **thẳng** với `a` qua một quan hệ khác (ví dụ "sinh ở nơi ông mất"); nếu không có thì nối qua 2 bước. Với claim conjunction, `t'` phải nối được với mọi entity khác trong claim.
3. **Sai theo đồ thị:** `t'` không nằm trong các giá trị `r` của `a`.
4. **Đồ thị đủ để khẳng định là sai:** chỉ dùng các quan hệ mà ≥ 90% chủ thể có đúng một giá trị (nơi sinh, ngày sinh, ngày mất…).
5. **Không gần nghĩa:** quan hệ dùng để nối không đồng nghĩa với `r`. `birthPlace` và `deathPlace` được coi là khác nhau.
6. **Không "họ hàng" với `t`:** không nối thẳng, không nằm trong hoặc chứa `t`, tên không chứa nhau.
7. **Chỉ thay nguyên từ** trong câu.

Nguồn gồm 3.215 claim True ở dev. Script tạo được 262 cặp (claim, entity thay thế) từ 120 fact. Claim đọc từng cặp và gắn nhãn:

| Nhãn của Claude | Số claim | Ví dụ |
|---|---:|---|
| Chắc chắn sai: **giữ lại** | **222** | *"The biggest city in India is called Karachi."* |
| Thực ra đúng: bỏ | 15 | *"Franklin University Switzerland is in Ticino."* |
| Không rõ: bỏ | 25 | Số tầng của một toà nhà không tra được; claim dạng câu hỏi |

**Tập cuối:** 222 claim từ 104 fact. 102 claim có `t'` nối **thẳng** với `a`, 120 claim nối qua 2 bước. 157 claim lấy từ one-hop, 65 từ conjunction. Toàn bộ nằm trong `named/k2n_contrast_final_dev.tsv`.

### 4.4 Kiểm chứng nhãn

Tập đối chứng do máy và Claude dựng, nên **nhãn phải được người kiểm tra trước khi kết quả K3 được tính là chính thức**:

- **File chấm:** `named/K2_ANNOTATION_100.csv`, gồm 100 claim: 85 claim lấy ngẫu nhiên từ tập 222 và 15 claim gốc (True) trộn vào để người chấm không mặc định mọi claim đều sai. Người chấm làm độc lập, không xem nhãn của Claude. Đáp án nằm ở file `…_KEY_…`, chỉ mở sau khi chấm xong.
- **Ngưỡng H3:** người chấm đồng ý ≥ 90% với nhãn False. Nếu không đạt thì tập này không được dùng.
- **Khoá dữ liệu:** mã SHA-256 của tập 222 claim, file nhãn và file chấm được ghi vào `named/K2_FROZEN_SHA256.txt` **trước khi** cho model chạy. Sau khi thấy kết quả, không sửa, thêm hay bớt claim nào.
- **Lệch so với kế hoạch:** kế hoạch ban đầu dùng 300 claim multi-hop và lọc bằng NLI. Thực tế dùng claim one-hop và conjunction, lọc bằng Claude thay cho NLI. Lý do ở mục 4.2. Câu hỏi nghiên cứu và các ngưỡng H1/H2/H3 giữ nguyên.

## 5. K3: FEVER và P2 trên tập đối chứng (tạm thời)

### 5.1 Cách chạy

Chỉ chạy suy luận, không train. Đầu vào được tạo **theo đúng cách của FactKG** ([`k2_make_inputs.py`](../fever2026_bridge/k2_make_inputs.py)):
- **One-hop:** dùng hàm `get_one_hop_subgraph` và `KG.search` của code FEVER gốc, áp lên `Entity_set` của mỗi claim.
- **Bridge cho P2:** dùng `bridge_retrieval.py` và `build_injected.py` với tham số như lúc train P2.

Hai checkpoint được chấm:
- **FEVER** tái lập (test 92,60);
- **P2 seed 57**, code cũ: epoch 10, dev 94,92, test 95,34. Đây là checkpoint tốt nhất.

Kèm theo là **130 claim gốc** (True) của cùng 104 fact, dùng làm đối chứng.

**Kiểm tra đầu vào tạo lại.** `KG.search` chọn ngẫu nhiên một phần path, nên đầu vào tạo lại không trùng từng chữ với file gốc. So trên 130 claim gốc:

| | Đầu vào gốc của FactKG | Đầu vào tạo lại | Dự đoán giống nhau |
|---|---:|---:|---:|
| FEVER | 100,0% (khớp lần chạy dev trước: 130/130) | 98,5% | 128/130 |
| P2 seed 57 | 98,5% (khớp: 130/130) | 98,5% | 130/130 |

Như vậy đầu vào tạo lại cho kết quả gần như y hệt đầu vào gốc.

### 5.2 Kết quả

Accuracy trên claim đối chứng là tỷ lệ model đoán **False**:

| Tập con | n | FEVER | **P2 seed 57** | Luật "có nối ⇒ True" |
|---|---:|---:|---:|---:|
| **Toàn bộ** | 222 | 51,8 [43,4; 60,1] | **39,6** [31,4; 48,0] | 0,0 |
| `t'` nối **thẳng** với `a` | 102 | 13,7 | 17,6 | 0,0 |
| `t'` nối qua 2 bước | 120 | 84,2 | 58,3 | 0,0 |
| Nguồn one-hop | 157 | 51,0 | 31,2 | 0,0 |
| Nguồn conjunction | 65 | 53,8 | 60,0 | 0,0 |

Luật kết nối thấy đường nối ở cả 222/222 claim, đúng như thiết kế của tập.

**Cùng một fact, hai claim.** Xét các fact mà model trả lời đúng claim gốc (FEVER 219/222, P2 220/222): FEVER bác bỏ được claim đối chứng tương ứng ở 51,1%, P2 chỉ ở 39,5%. Nghĩa là model biết claim gốc đúng nhưng vẫn nhận luôn claim sai.

**P2 so với FEVER (McNemar):** chỉ P2 đúng 17 claim, chỉ FEVER đúng 44 claim, p = 0,0007. Chênh lệch FEVER − P2 là 12,2 điểm, khoảng tin cậy 95% [4,1; 20,4].

**Theo quan hệ của fact gốc** (n ≥ 5):

| Quan hệ | n | FEVER | P2 | Ví dụ claim đối chứng |
|---|---:|---:|---:|---|
| `country` | 52 | 86,5 | 59,6 | *"Lahore is in Egypt."* |
| `leaderName` | 38 | 36,8 | 47,4 | *"The Russian leader is called Georgy Poltavchenko."* |
| `birthDate` | 11 | **0,0** | **0,0** | *"Hans Hansen was born on March 8th, 1970."* (ngày mất) |
| `birthYear` | 10 | 10,0 | 10,0 | *"Doug Wright was born in 1948."* |
| `established` | 8 | 75,0 | 37,5 | |
| `deathDate` | 6 | 33,3 | 0,0 | *"Mary Soames died on June 14, 1994."* |
| `floorCount` | 5 | 0,0 | 20,0 | |

### 5.3 Diễn giải

1. **Theo ngưỡng đặt trước, kết quả nghiêng về H1** (P2 ≤ 60% thì kết luận P2 chủ yếu dựa vào kết nối). P2 đạt 39,6%, và cận trên của khoảng tin cậy (48,0) vẫn dưới 60.
2. **Không riêng P2.** Khi `t'` nối **thẳng** với `a`, cả FEVER lẫn P2 chỉ đúng khoảng 15%. Với ngày sinh, cả hai đúng **0/11**: thấy người và ngày có cạnh nối là nhận, bất kể cạnh đó là `birthDate` hay `deathDate`. Với *"Hans Hansen was born on March 8th, 1970"*, đầu vào của FEVER có cả cạnh `Hans_Hansen —birthDate→ 1920-11-14`, vậy mà FEVER vẫn trả lời True. Nói cách khác, model train trên FactKG chưa học được việc phân biệt quan hệ. Điều này khớp với mục 1.2 của báo cáo 25/11: FactKG gần như không có claim False nào có đường nối, nên model không bao giờ phải học việc này.
3. **Bridge làm P2 dễ bị lừa hơn khi đường nối đi qua 2 bước:** P2 58,3% so với FEVER 84,2%. Ví dụ *"Lahore is in Egypt"*: đầu vào one-hop của FEVER có sẵn cạnh `Lahore —country→ Pakistan` nên FEVER bác bỏ được. Còn P2 được đưa thêm bridge `Lahore ← birthPlace — Salima Ikram — residence → Egypt` và chấp nhận claim. Tương tự với *"Mary Soames died on June 14, 1994"*: FEVER thấy ngày mất thật (31/5/2014) nên trả lời False, còn P2 đi theo bridge `1994-06-14 ← termStart — Nicholas Soames — child → Mary Soames` (con trai bà nhậm chức ngày đó) nên trả lời True. Điều này khớp với K5: P2 bác bỏ đường nối *vô nghĩa*, nhưng một đường nối *trông hợp lý* thì nó coi là bằng chứng cho True.
4. **Cả hai model vẫn đúng ≥ 98% trên claim gốc,** nên điểm thấp trên tập đối chứng không do đầu vào bị lỗi.

### 5.4 Hạn chế (cần nêu trong paper)

- **Tạm thời:** nhãn của tập đối chứng chưa có người kiểm tra (mục 4.4). Nếu người chấm không đồng ý ≥ 90% thì kết quả không dùng được.
- **Kích thước nhỏ:** 222 claim nhưng chỉ từ 104 fact, nên khoảng tin cậy rộng. Một số claim đọc hơi kỳ vì cách thay chữ, ví dụ *"200 Public Square is in Istanbul, Ohio"*.
- **Phạm vi:** tập chỉ gồm claim one-hop và conjunction, chưa có multi-hop (lý do ở mục 4.2).
- **Dev đã được dùng để chọn epoch** cho P2. P2 không học trên dev, nhưng vẫn cần nêu rõ.
- **Mới chấm một checkpoint P2** (seed 57). Cần chấm thêm seed 43, P2 sửa và FEVER sửa. Việc này chỉ là suy luận, khoảng 10 phút.

## 6. Ý nghĩa cho paper

Kết quả này đi đúng theo hướng đề xuất ở báo cáo 25/11, mục 4: *"FactKG đang đo kết nối, chưa đo kiểm chứng"*. Có ba ý chính:

1. **Chẩn đoán** (K1, mục 1 báo cáo 25/11): một luật một bit "có đường nối" đạt điểm ngang P2.
2. **Tập đối chứng** (K2–K3): khi claim sai nhưng vẫn có đường nối, hai baseline mạnh (FEVER 92,6% và P2 95,3% trên test gốc) chỉ còn 52% và 40%. Riêng loại nối thẳng, cả hai còn khoảng 15%.
3. **Bridge là con dao hai lưỡi** (K3, K5): bridge giúp multi-hop +12 điểm trên FactKG, nhưng làm model dễ nhận đường nối hợp lý mà sai.

Bước tiếp theo của paper là **phần 3 (sửa)**: train với "path giả", tức thêm vào tập train các claim False có đường nối, rồi đo lại trên cả FactKG gốc lẫn tập đối chứng.

## 7. Việc tiếp theo

| # | Việc | Cần |
|---|---|---|
| 1 | **Chấm 100 claim** của `K2_ANNOTATION_100.csv`. Nên có thêm một người chấm độc lập | Người, khoảng 45 phút mỗi người |
| 2 | Chấm tập đối chứng bằng P2 seed 43, P2 sửa, FEVER sửa và HYBRID | GPU khoảng 2 GB, khoảng 10 phút |
| 3 | K4: quét các paper trích dẫn FactKG để chắc chưa ai công bố phát hiện này | CPU / web |
| 4 | Mở rộng tập đối chứng: thêm phần multi-hop đáng tin (số và ngày cụ thể, quan hệ kiểu "người kế nhiệm"), sửa các claim đọc kỳ | CPU |
| 5 | ~~Seed 44 của P2~~ | Xong 1/12: 94,77; ba seed 95,00 ± 0,31 (mục 2) |
| 6 | Phần 3: train với claim False có đường nối | GPU, khoảng 3–6 giờ mỗi lượt |

## 8. Cần thống nhất trong buổi họp

1. Có chấp nhận đổi nguồn của tập đối chứng (mục 4.2–4.3) không?
2. Ai chấm nhãn: một hay hai người?
3. Seed 44 đã xong. GPU tiếp theo dành cho phần 3 (train với path giả) hay cho việc chấm tập đối chứng bằng mọi checkpoint?

## Kết luận

1. Sửa lỗi scheduler không thay đổi kết luận: P2 vẫn hơn FEVER trên FactKG, nhưng không vượt HYBRID. Ba seed cho P2 **95,00 ± 0,31**, còn HYBRID không cần train đạt 95,16.
2. P2 có dùng tên quan hệ (K5), nhưng chủ yếu để bác bỏ đường nối vô nghĩa.
3. Trên tập đối chứng (sai nhưng có đường nối), P2 chỉ đúng 39,6% và FEVER 51,8%. Khi entity nối thẳng, cả hai còn khoảng 15%. Theo ngưỡng đặt trước, đây là bằng chứng cho H1. Kết quả còn tạm thời cho tới khi người chấm xác nhận nhãn.
