# Định hướng và khung paper: FactKG đo "có đường nối", chưa đo "kiểm chứng"

*Bản gộp, cập nhật 9/12/2026. File này thay cho ba file:*
- *`DINH_HUONG_PAPER_20261110.md`: định hướng phương pháp, 10/11;*
- *`DINH_HUONG_Q1_20261123.md`: định hướng Q1, 23–24/11;*
- *`PAPER_SKELETON_20261123.md`: khung paper bản 0, 23/11.*

*Xem lại bản cũ bằng `git show 31c045a:"ý tưởng + thực nghiệm/<tên file>"`. Số liệu đầy đủ và cách chạy nằm trong [báo cáo 25_11](báo%20cáo%2025_11.md), [báo cáo 2_12](báo%20cáo%202_12.md) và [báo cáo 2_12 - chi tiết](báo%20cáo%202_12%20-%20chi%20tiết.md).*

**Quy ước**

- Ký hiệu trạng thái: ✅ đã đo, có file kết quả; ⏳ đã có số nhưng còn tạm thời; ▶ đang chạy; ⬜ chưa làm.
- **Đặt trước:** ngưỡng quyết định được viết ra trước khi thấy kết quả.
- **Thăm dò:** phân tích làm sau khi đã thấy dữ liệu. Chỉ dùng để đặt giả thuyết, không dùng làm bằng chứng chính.
- Mỗi con số trỏ về một thí nghiệm E1–E14 (mục 2) hoặc một việc A0–A11 (mục 6). Số nào không có file kết quả thì không ghi.
- Phần tiếng Việt dùng dấu phẩy thập phân (95,06). Phần viết sẵn cho paper bằng tiếng Anh dùng dấu chấm (95.06).

**Mục lục:** 0. Tóm tắt · 1. Bối cảnh, vì sao đổi hướng · 2. Các việc đã làm (E1–E14) · 3. Lập luận · 4. Câu hỏi nghiên cứu và ngưỡng · 5. Khung paper · 6. Việc còn lại · 7. Nơi nộp · 8. Không làm, không nói · Phụ lục A–F · Nguồn

---

## 0. Tóm tắt

**Câu hỏi nghiên cứu.** Một verifier đạt điểm cao trên FactKG: điểm đó cho thấy nó kiểm tra quan hệ mà claim nêu, hay chỉ cho thấy nó biết các entity của claim có nối nhau trên KG?

**Những gì đã trả lời được**

1. **Kết nối gần như là nhãn.**
   - FactKG tạo claim sai bằng cách thay một entity bằng một entity nằm ngoài 4 bước trên DBpedia.
   - Có ba nhóm claim được tạo theo cách này: one-hop, conjunction và multi-hop, chiếm 76% tập test.
   - Ở ba nhóm này, các entity nối được với nhau trong ≤ 2 bước ở **95,2%** claim đúng, nhưng chỉ ở **6,4%** claim sai.
   - Vì vậy luật "có nối ⇒ đúng", không học tham số nào, đúng **94,41%** trên ba nhóm (E3, E13).
2. **Luật bằng model train lại.**
   - Ghép luật vào FEVER (BERT one-hop) cho **95,06 ± 0,09** (3 seed).
   - Con số này bằng P2, model train lại với đường nối nhiều bước: **95,00 ± 0,31**.
   - Ghép luật vào P2 thì không thêm gì.
   - P2 hơn FEVER chỉ ở những claim mà kết nối nói đúng nhãn (E5, E6, E13).
3. **Model train trên FactKG nhận claim sai khi entity có nối.**
   - Trên BD (bộ dữ liệu ngoài), model chỉ đoán đúng **6–10%** claim sai.
   - Trên Fact-FOLX-KG, với cùng nhãn False, P2 trả lời True nhiều hơn **41–44 điểm** khi các entity có nối. Lưu ý (9/12): ở nhóm này, "có nối" gần như trùng với dạng claim "all", còn "không nối" trùng với dạng "exist". Nếu so trong cùng dạng claim, mức chênh còn 9–15 điểm (E11, E14).
   - Trên tập đối chứng tự dựng (K2): P2 đúng 39,6%, FEVER đúng 51,8%. Kết quả này còn tạm thời (E9–E11).
4. **Lỗi đi theo cách tạo claim sai bằng thay entity.**
   - Trên toàn bộ FOLX, luật chỉ đạt 56,1%.
   - Trên phần FOLX được dựng giống FactKG, luật đạt 89,7% (E11, thăm dò). Trên tập train FOLX, là dữ liệu chưa nhìn, luật đạt **89,5%**, vượt ngưỡng đặt trước 85% (A4 ✅).
5. **Vì sao FactKG chọn khoảng cách.**
   - Khoảng cách xa **bảo đảm** claim là sai.
   - Claim sai mà entity vẫn nối thì khó bảo đảm là sai. Với claim multi-hop, chỉ 20–63% claim thay thế là chắc chắn sai.
   - Nếu chỉ dùng quan hệ có một giá trị (nơi sinh, ngày sinh…) và chủ thể được nêu tên, tỷ lệ này lên khoảng 85% (E8, chờ người chấm).

**Loại paper.** Paper đánh giá tính hợp lệ của benchmark: chỉ ra một đường tắt sinh ra từ cách tạo dữ liệu. Kèm theo là quy trình tạo claim sai có nối và cách train để sửa lỗi. Đây không phải paper phương pháp SOTA, cũng không phải benchmark mới.

**Thông điệp một câu (dùng cho paper):** *FactKG certifies refuted claims by graph distance, so graph connectivity predicts the label; verifiers trained on it accept false claims whose entities are linked, and certifying falsity through functional relations instead of distance gives negatives that are both valid and linked.*

**Đóng góp dự kiến**

| | Đóng góp | Bằng chứng | Trạng thái |
|---|---|---|---|
| C1 | Chẩn đoán: kết nối làm lộ nhãn. Phần các model tìm path tăng thêm trên leaderboard chỉ bằng đúng một bit kết nối | E3, E5, E6, E13 | ✅ |
| C2 | Verifier train trên FactKG không kiểm tra quan hệ khi entity có nối | E10, E11 ✅; E9 ⏳; cơ chế E7 ✅ | ✅ trên dữ liệu ngoài, ⏳ trên tập tự dựng |
| C3 | Đánh đổi giữa "chắc chắn sai" và "có nối"; quy trình xác nhận claim sai bằng quan hệ một giá trị; tập đối chứng đã chấm nhãn | E8, A1, A1b, A3 | ⏳ |
| C4 | Lỗi đi theo cách thay entity, và xuất hiện ở dataset KG thứ hai | E11, A4 | ✅ (A4 đặt trước: 89,5% trên train FOLX) |
| C5 | Cách sửa bằng dữ liệu; khuyến nghị benchmark báo baseline "chỉ dùng kết nối" | A6, E14 | A6 ⬜; E14 ✅ một seed, kết luận "một phần" |

**Mức hiện tại** (đây là nhận định, không phải xác suất được nhận):
- Đủ cho một bài workshop về C1 và C2.
- Chưa đủ cho Findings hay tạp chí Q1. Còn ba việc quyết định:
  1. người chấm nhãn K2 (A1);
  2. chạy một phương pháp sinh chương trình như PGR trên K2 và BD (A5);
  3. phần sửa lỗi, chạy 3 seed (A6).
- Phải làm xong K4 (A7) thì mới được viết "chưa ai công bố".

---

## 1. Bối cảnh, vì sao đổi hướng

### 1.1 Bài toán và dữ liệu

**FactKG** (Kim et al., ACL 2023)
- Đầu vào: một claim tiếng Anh và `Entity_set`, tức các entity DBpedia có trong claim.
- Nhãn: SUPPORTED hoặc REFUTED. KG dùng là DBpedia 2015.
- Kích thước: train 86.367, dev 13.266, test 9.041.
- Năm nhóm claim: one-hop, conjunction, existence, multi-hop, negation.
- Train và dev có `Evidence` (chuỗi quan hệ vàng). Test không có.

**Cách FactKG tạo claim sai** (mục 3.1 của paper)
- Thay entity bằng ẽ nằm *"outside 4-hops from all entities in C on DBpedia"*. Cách này dùng cho conjunction, multi-hop và một phần one-hop.
- Thay relation: chỉ dùng ở one-hop.
- Existence dùng relation khác. Negation được thêm vào sau.
- Kiểm tra chất lượng (mục 3.3): hai người chấm 1.000 claim đã thay thế, 99,4% đúng là Refuted.
- FactKG có báo baseline chỉ đọc claim (BERT 65,20), nhưng không báo baseline chỉ dùng cấu trúc graph.

**Fact-FOLX-KG** (Hao & Wu, ACL 2026)
- 43.821 claim, cùng KG DBpedia 2015.
- Năm nhóm: Quant_Free, FOL_Quant, Counting_Quant, Counting_Comparison, Entity_Comparison.
- Sau khi chuyển sang định dạng FactKG và bỏ 60 claim trùng chữ: train 31.491, dev 6.106, test 6.164.

**BD** (Syed et al., CIKM 2018)
- 406 triple DBpedia về nơi sinh và nơi mất.
- Claim sai được tạo bằng cách đổi nơi sinh thành nơi mất, và ngược lại.
- 386 claim chấm được.

**Các hệ thống**
- **FEVER** (P0): BERT-base đọc các quan hệ one-hop quanh entity của claim. Đây là bản tái lập của Opsahl (2024) và Upadhyay et al. (FEVER 2026).
- **P2**: cùng model, thêm tối đa 5 *bridge* (đường nối 2–3 bước giữa các entity) vào đầu vào, rồi train lại.
- **RULE**: claim đúng khi và chỉ khi mọi cặp entity nối được trong ≤ 2 bước.
- **HYBRID(X)**: giữ đáp án của model X, trừ một số claim thì dùng RULE. Đó là những claim có ≥ 1 cặp entity, không có từ phủ định và chưa nối thẳng hết các cặp. Trên test có 5.483/9.041 claim như vậy.

### 1.2 Diễn biến

| Thời gian | Việc | Kết quả, và câu hỏi dẫn tới bước sau |
|---|---|---|
| Trước 10/11 | Tái lập FEVER (E1) | Test 92,60. Multi-hop yếu nhất và chiếm 54% số lỗi ⇒ tìm cách sửa multi-hop (10 hướng A–J, phụ lục E) |
| 15–18/11 | Bridge: P1 không train lại, P2 train lại (E2) | P2 đạt 95,34, multi-hop tăng 12,9 ⇒ P2 tăng vì đọc quan hệ, hay vì thấy entity có nối? |
| 23/11 | Thử luật kết nối trên dev | Luật đạt multi-hop 94,71, cao hơn P2 (93,90). HYBRID 94,99 ≈ P2 94,92 ⇒ nghi kết nối làm lộ nhãn |
| 24/11 | K1: chạy luật trên test một lần (E3); phát hiện lỗi scheduler (E4) | HYBRID 95,16 so với P2 95,34, p = 0,48 ⇒ đổi hướng paper |
| 25/11–1/12 | Sửa scheduler, thêm seed, K5, K2, K3 (E4–E9) | P2 không hơn HYBRID. P2 có dùng tên quan hệ, nhưng chỉ để loại đường nối vô nghĩa. Trên K2, P2 chỉ đúng 39,6% |
| 2–8/12 | BD, thêm seed cho FEVER, FOLX (E10, E11) | H1 đứng vững trên dữ liệu ngoài. Lỗi đi theo cách thay entity |
| 9/12 | Phân tích theo ô trên test (E13); FOLX-T (E14) ✅ một seed; A4 ✅; gộp tài liệu | — |

### 1.3 Vì sao đổi hướng

**Không nhận P2 là SOTA.**
- Bộ research-skill bắt kiểm tra phương án đơn giản nhất (Parsimony Gate).
- Ở đây phương án đơn giản nhất là một luật một bit, không cần train. Luật này cho kết quả bằng P2 (95,06 ± 0,09 so với 95,00 ± 0,31). Ghép luật vào P2 cũng không tăng thêm gì.
- Reviewer nào biết quy tắc "ngoài 4 bước" cũng sẽ hỏi đúng câu này.
- Vì vậy P2 trở thành **đối tượng nghiên cứu** (một model biết kết nối), không còn là đóng góp của paper.

**Không dựng benchmark mới.**
- Paper chỉ cần đo **một lỗi cụ thể**: claim sai mà entity vẫn nối.
- Một tập đối chứng (contrast set, Gardner et al. 2020) đủ cho việc này, và rẻ.
- Một benchmark đầy đủ đòi hỏi nhiều hơn hẳn:
  - phải phủ mọi loại claim, trong khi với multi-hop hiện chưa tạo được claim sai đáng tin (E8);
  - phải chấm nhãn quy mô lớn;
  - phải so với FOLX và các bộ khác.
- Benchmark mới cũng biến bài thành paper tài nguyên, bị chấm theo tiêu chí khác.
- Phần mới của ta là chẩn đoán, nguyên tắc tạo claim sai và cách sửa.

**Phát biểu "tốt hơn" duy nhất còn hợp lệ:** sau khi sửa (A6), model đúng nhiều hơn trên tập đối chứng mà không mất điểm trên FactKG. Đó là phát biểu "cách sửa có tác dụng", không phải SOTA.

---

## 2. Các việc đã làm

Mỗi việc ghi năm ý:
- **Mục tiêu:** trả lời câu hỏi gì.
- **Lý do:** quan sát nào dẫn tới việc này.
- **Đã kiểm chứng:** kết quả và mức chắc chắn.
- **Dùng cho paper:** đỡ luận điểm hoặc bảng nào.
- **Còn thiếu:** việc còn phải làm.

### E1. P0: tái lập FEVER ✅
- **Mục tiêu:** có một baseline khớp với số đã công bố.
- **Lý do:** mọi so sánh sau đều cần một baseline đúng. Bộ skill yêu cầu tái lập tham chiếu trước khi kết luận bất cứ điều gì.
- **Đã kiểm chứng:**
  - Test đạt 92,60, paper FEVER 2026 báo 92,68. Khoảng tin cậy 95% của overall là ±0,54, nên coi hai số là bằng nhau.
  - Ba seed: 92,24 ± 0,42.
  - Multi-hop yếu nhất (80,68), chiếm 362/669 lỗi.
- **Dùng cho paper:** dòng baseline trong bảng T1.
- **Còn thiếu:** chưa thử công thức của Opsahl (LR 5e-5, batch 4, đạt 93,49). Hướng mới không cần việc này; chỉ ghi vào phần giới hạn.

### E2. P1, P2: thêm bridge ✅
- **Mục tiêu:** sửa multi-hop bằng cách đưa đường nối giữa các entity vào đầu vào.
- **Lý do:** đầu vào one-hop không chứa entity ở giữa của claim multi-hop.
- **Đã kiểm chứng:**
  - P2 đạt 95,00 ± 0,31 (seed 57: 95,34; seed 43: 94,88; seed 44: 94,77).
  - Multi-hop 93,76 ± 0,68, so với 80,40 của FEVER.
  - Có cái giá: so với FEVER cùng dùng scheduler đúng, conjunction giảm 1,43 (p = 0,002), negation giảm 1,83 (p = 0,04).
- **Dùng cho paper:**
  - P2 là model biết kết nối, dùng làm đối tượng nghiên cứu.
  - Cách lấy bridge là ý tưởng cũ của dòng path-based fact checking (Ciampaglia et al. 2015, PredPath 2016, Knowledge Stream 2017). Paper ghi là dùng lại, không nhận là mới.
- **Còn thiếu:** ghi tham số bridge vào phụ lục paper: `max_degree` 500.000; ngân sách 3 bước là 2.000.000 lượt duyệt cạnh.

### E3. K1: luật kết nối trên test ✅ đặt trước
- **Mục tiêu:** xem một luật không học tham số nào có bằng P2 không.
- **Lý do:**
  - FactKG chọn entity thay thế nằm ngoài 4 bước, nên claim sai gần như không có đường nối ngắn.
  - Thử trên dev ngày 23/11, luật đạt multi-hop 94,71.
- **Đã kiểm chứng:**
  - Luật được đóng băng ngày 23/11 và chạy trên test đúng một lần ngày 24/11.
  - Ngưỡng đặt trước: HYBRID ≥ 94,5 ⇒ xác nhận.
  - Kết quả: HYBRID 95,16. Luật đạt multi-hop 93,97, cao hơn P2 seed 57 (93,60). HYBRID so với P2: p = 0,48.
- **Dùng cho paper:** lõi của C1 (bảng T1).
- **Còn thiếu:** không. Không chạy biến thể nào khác của luật trên test.

### E4. Lỗi scheduler ✅
- **Mục tiêu:** loại trừ khả năng kết quả E3 là do lỗi code.
- **Lý do:**
  - `train.py` gốc gọi `scheduler.step()` mỗi epoch một lần thay vì mỗi batch.
  - Hệ quả: LR bằng 0 suốt epoch 1, sau đó chỉ đạt tối đa 18% giá trị đặt (phụ lục C).
  - Bộ skill xếp loại này là lỗi kỹ thuật: phải sửa trước khi kết luận, và không được tính là gap.
- **Đã kiểm chứng:**
  - Với scheduler đúng: P2 94,67, FEVER 92,90. P2 hơn 1,77 (p = 9e-9), riêng multi-hop hơn 12,38.
  - HYBRID so với P2 đã sửa: p = 0,079.
  - Sửa lỗi không làm điểm tăng; cả hai model overfit sau 1–4 epoch.
- **Dùng cho paper:** chứng minh C1 vững; ghi ở phụ lục để minh bạch.
- **Còn thiếu:** không. Không suy ra rằng số của FEVER 2026 hay Opsahl bị ảnh hưởng, vì mình mới đọc code upstream, chưa chạy code của họ.

### E5. Ba seed ✅
- **Mục tiêu:** báo trung bình ± độ lệch chuẩn thay cho kết quả một lần chạy.
- **Lý do:** seed 57 của P2 tốt hơn hẳn hai seed kia (p = 0,025 và 0,003), nên con số 95,34 không đại diện.
- **Đã kiểm chứng:**
  - FEVER 92,24 ± 0,42; P2 95,00 ± 0,31; HYBRID 95,06 ± 0,09.
  - HYBRID so với P2 cùng seed: p = 0,48 / 0,53 / 0,43, tức không khác nhau ở seed nào.
- **Dùng cho paper:** bảng T1 có ± độ lệch chuẩn. Không dùng 95,34 làm số chính.

### E6. Ghép luật vào mọi checkpoint ✅
- **Mục tiêu:** đo xem điểm của mỗi model trùng bao nhiêu với thông tin "có nối hay không".
- **Lý do:** nếu P2 chỉ học thêm thông tin kết nối, thì ghép luật vào P2 sẽ không tăng điểm, còn ghép vào FEVER sẽ tăng nhiều.
- **Đã kiểm chứng:**
  - FEVER + luật: tăng 2,5 đến 3,3 điểm. FEVER đã sửa + luật đạt 95,39, cao nhất trong mọi cấu hình.
  - P2 + luật: thay đổi từ −0,19 đến +0,37, không có ý nghĩa ở seed nào.
  - P2 trùng đáp án với luật ở 92,5–93,8% claim.
  - Ở khoảng 350 claim mà P2 khác luật, P2 và luật đúng xấp xỉ nhau.
- **Dùng cho paper:** C1, phần hệ quả trên leaderboard (bảng T3).
- **Còn thiếu (tùy chọn):** làm tương tự với dự đoán đã công bố của KG-GPT hoặc PGR, nếu lấy được.

### E7. K5: che tên quan hệ trong bridge ✅ đặt trước
- **Mục tiêu:** xem P2 có đọc tên quan hệ trên bridge không.
- **Lý do:** E6 cho thấy P2 gần như trùng với luật; cần biết nó có dùng thêm tên quan hệ hay không.
- **Đã kiểm chứng:**
  - Ngưỡng đặt trước (giảm < 3 điểm ⇒ không đọc) **không đạt**: multi-hop dev giảm 4,05 / 5,68 / 7,96 điểm ở ba model P2.
  - Nhưng claim đúng gần như không đổi (92,0–95,4%).
  - Claim sai giảm từ 92–95% xuống 79–85%.
  - 78–100% số dự đoán bị đổi đều chuyển sang True.
- **Dùng cho paper:**
  - Giải thích cơ chế của C2: có đường nối thì model nghiêng về True; tên quan hệ chỉ được dùng để **loại** đường nối vô nghĩa.
  - Ngăn một phát biểu sai: "P2 không đọc quan hệ".
- **Còn thiếu:**
  - Lúc train, model chưa từng thấy token `[REL]`, nên kết quả chỉ là ước lượng.
  - Biến thể sạch hơn (tùy chọn): thay mỗi quan hệ bằng một quan hệ có thật khác.

### E8. K2: tạo claim sai mà entity vẫn nối ⏳
- **Mục tiêu:** tạo đúng loại claim mà FactKG thiếu, nơi luật kết nối luôn đoán sai.
- **Lý do:**
  - Chỉ loại claim này mới tách được H1 (model dựa vào kết nối) với H2 (model kiểm tra quan hệ).
  - Ngoài nhóm negation, test FactKG chỉ có 222 claim loại này (2,5% test), phần lớn là claim one-hop được tạo bằng thay relation (E13).
- **Đã kiểm chứng:**
  - **Nguồn multi-hop không dùng được.**
    - Qua 5 phiên bản luật lọc, chỉ 20–63% claim là chắc chắn sai. Claude đọc 30–60 claim cho mỗi phiên bản.
    - Nguyên nhân: claim multi-hop giấu entity ở giữa, ví dụ "He was born in Moscow and played for X".
    - Sau khi thay entity, claim trở thành "có ai đó…". KG thiếu nhiều người nên không chứng minh được claim đó sai.
  - **Nguồn one-hop và conjunction** (chủ thể được nêu tên):
    - Chỉ dùng quan hệ mà ≥ 90% chủ thể có đúng một giá trị, cùng 7 điều kiện lọc.
    - Thu được 262 cặp. Claude gắn nhãn: 222 sai, 15 thực ra đúng, 25 không rõ (khoảng 85% sai).
    - Tập cuối gồm 222 claim từ 104 fact: 102 claim nối thẳng, 120 claim nối qua 2 bước; 157 claim từ one-hop, 65 từ conjunction.
    - Mã SHA-256 của tập được khoá trước khi chạy model.
- **Dùng cho paper:** là tập đối chứng cho C2, và cho số liệu về sự đánh đổi ở C3 (mục 3.2).
- **Còn thiếu:**
  - Người chấm nhãn (A1, A1b).
  - Mở rộng tập và chia nửa khoá (A3).
  - Sửa vài câu bị thay chữ kỳ, ví dụ "200 Public Square is in Istanbul, Ohio".
  - Bộ sinh cần `Evidence` vàng, nên chạy được trên train và dev, **không** chạy được trên test.

### E9. K3: FEVER và P2 trên tập K2 ⏳ đặt trước
- **Mục tiêu:** phép thử quyết định giữa H1 và H2.
- **Đã kiểm chứng (tạm thời):**
  - Ngưỡng đặt trước: P2 ≤ 60% ⇒ H1; P2 ≥ 85% ⇒ H2.
  - P2 seed 57 đúng 39,6% [31,4; 48,0]; FEVER đúng 51,8% [43,4; 60,1]. Khoảng tin cậy tính bằng bootstrap theo fact.
  - Khi entity nối thẳng: P2 17,6%, FEVER 13,7%.
  - Khi nối qua 2 bước: P2 58,3%, FEVER 84,2%. Bridge làm P2 dễ bị lừa hơn.
  - Claim về ngày sinh: cả hai đúng 0/11.
  - Trên claim gốc, cả hai đúng ≥ 98%.
  - P2 so với FEVER: McNemar p = 0,0007.
- **Dùng cho paper:** C2 trên tập tự dựng, kèm ví dụ ("Lahore is in Egypt"; "Mary Soames died on June 14, 1994").
- **Còn thiếu:** A1 (nhãn), A2 (chấm bằng mọi checkpoint), A5 (PGR).

### E10. BD: bộ dữ liệu ngoài ✅ đặt trước
- **Mục tiêu:** kiểm chứng kết quả K3 trên một bộ do nhóm khác dựng.
- **Lý do:**
  - K2 do mình tự sinh, nên có thể bị nghi là dựng sai.
  - BD được dựng năm 2018 chính để bắt các hệ thống *"only check if the subject and object have a relation to each other"*.
- **Đã kiểm chứng:**
  - Ngưỡng giống K3.
  - Trên claim sai: P2 đúng 9,8 ± 0,5% (3 seed), FEVER 5,7%, mọi checkpoint đều trong khoảng 5–10%.
  - Trên claim đúng: 90–95%.
  - Khi đầu vào có sẵn cạnh ngược, ví dụ cạnh `deathPlace` cho claim "born in": chỉ đúng 0/75 và 1/82.
- **Dùng cho paper:** C2. Đây là bằng chứng độc lập mạnh nhất hiện có (bảng T4).
- **Còn thiếu:** BD nhỏ (193 claim sai), chỉ có hai quan hệ, câu theo mẫu. Nêu trong phần giới hạn.

### E11. FOLX: luật kết nối và chuyển miền ✅
- **Mục tiêu:**
  - (a) xem lỗi có lặp lại ở một dataset KG khác không;
  - (b) xem model train trên FactKG có bám theo kết nối trên dữ liệu mới không.
- **Lý do:** paper Q1 cần dataset thứ hai. FOLX dùng cùng DBpedia 2015 nhưng không có quy tắc "ngoài 4 bước".
- **Đã kiểm chứng:**
  - (a) Ngưỡng đặt trước: luật ≥ 85% ⇒ lỗi lặp lại; ≤ 65% ⇒ lỗi riêng của FactKG.
    - Kết quả trên test: 56,1% ⇒ **riêng FactKG**, xét trên toàn bộ dataset.
    - Thăm dò: 874 claim "and" của nhóm Quant_Free (dev + test) được lấy từ WebNLG, claim sai tạo bằng thay entity giống FactKG. Trên các claim này, luật đạt 89,7%. Tỷ lệ có nối là 89,7% với claim đúng và 10,3% với claim sai.
  - (b) Ở nhóm FOL_Quant, với nhãn False: tỷ lệ trả lời True khi có nối, trừ đi tỷ lệ đó khi không nối:
    - P2: +41,2 đến +43,5 điểm;
    - FEVER: +17,1;
    - FEVER đã sửa scheduler: +10,6.
  - P2 trùng đáp án với luật (68–72%) nhiều hơn trùng với nhãn đúng (56–59%).
  - **Lưu ý, thấy ngày 9/12 khi phân tích E14:** ở FOL_Quant nhãn False, "có nối" gần như trùng với dạng claim.
    - Trên test, 332/336 claim có nối là dạng "all" (claim theo mẫu); 93/99 claim không nối là dạng "exist" (tạo bằng thay entity).
    - Vì vậy +41–44 điểm là chênh lệch giữa claim "all" sai và claim "exist" sai, không chỉ là chênh do kết nối.
    - Cách đo sạch hơn (thăm dò): chỉ so trong cùng nhóm, cùng dạng claim, cùng nhãn. Lấy những ô có ≥ 15 claim có nối và ≥ 15 claim không nối, rồi gộp lại.
      - P2 train trên FactKG: +8,7 đến +14,6 điểm (nhãn False), +13,4 đến +20,3 (nhãn True).
      - FEVER: +5,6 / +6,2 (False), +11,5 / +4,8 (True).
      - Mức chênh tập trung ở vài ô. Ví dụ Quant_Free "and" nhãn False: P2 +42 đến +50. FOL_Quant "all" nhãn True: P2 +52 đến +65.
    - Nguồn: `results_20261209_folx_train/folx_train_summary.txt`.
- **Dùng cho paper:** C4, và là bằng chứng thứ ba cho C2 (bảng T5). Trong T5 phải dùng con số so trong cùng dạng claim, không dùng +41–44 đứng một mình.
- **A4 ✅ (9/12):** kiểm tra lại ý (a) với ngưỡng đặt trước, trên dữ liệu chưa nhìn là tập train FOLX.
  - Claim "and" của Quant_Free: n = 2.244. Có nối: 90,5% với claim đúng, 11,4% với claim sai. Luật đạt **89,5%**, vượt ngưỡng 85% ⇒ lỗi do thay entity lặp lại.
  - Kiểm tra chéo: dev 90,0%, test 89,3%, khớp với 89,7% trên dev + test.
  - Các nhóm khác trên train: "or" 56,9%, "negative" 10,4% (ngược chiều), toàn bộ 56,7%.
  - Nguồn: `results_20261209_folx_train/a4_train_rule.{py,txt}`.

### E12. K4: đã có ai công bố chưa (mới làm một phần)
- **Mục tiêu:** không nhận là mới một điều người khác đã công bố.
- **Đã kiểm chứng:**
  - Đã lọc 130 paper trích dẫn FactKG (lấy từ Semantic Scholar) theo tên và tóm tắt. Chưa thấy bài nào nêu lỗi kết nối.
  - Có một tiền lệ gần: BD (2018) đã biết lỗi "chỉ kiểm tra có quan hệ" ở các hệ kiểm chứng KG thế hệ trước.
- **Dùng cho paper:**
  - Viết phần related work.
  - Khoanh phần mới thành hai ý: (i) chính cách tạo FactKG khiến verifier neural mắc lại lỗi này; (ii) đo được mức độ của lỗi.
- **Còn thiếu:** A7.

### E13. Phân tích theo ô trên test FactKG ✅ thăm dò (9/12)
- **Mục tiêu:**
  - xem model làm thế nào khi kết nối nói ngược với nhãn;
  - xem FactKG còn đo được gì ngoài kết nối.
- **Lý do:** E6 cho thấy P2 trùng luật ở 93% claim; cần biết P2 hơn FEVER ở phần nào.
- **Đã kiểm chứng:** chỉ đọc lại dự đoán có sẵn của 6 checkpoint; kết quả ở [`linked_by_group.txt`](../fever2026_bridge/results_20261209_cells/linked_by_group.txt).
  - Ba nhóm one-hop, conjunction, multi-hop có 6.857 claim (75,8% test). Tỷ lệ có nối: 95,2% ở claim đúng, 6,4% ở claim sai. Luật đúng 94,41%, theo từng nhóm là 91,33 / 96,61 / 93,97, khớp với K1.
  - Chỉ có **383 claim** mà kết nối nói ngược với nhãn: 222 claim sai mà có nối, 161 claim đúng mà không nối. Số này bằng 5,6% của ba nhóm, tức 4,2% toàn bộ test.
  - So sánh trung bình 3 seed:
    - ở 6.474 claim luật đoán đúng: P2 96,9, FEVER 92,6 (P2 hơn 4,3 điểm);
    - ở 383 claim luật đoán sai: P2 73,5, FEVER 78,3 (P2 kém 4,8 điểm).
  - Tức là **P2 hơn FEVER hoàn toàn nhờ phần mà kết nối nói đúng nhãn.** Phần P2 kém đến chủ yếu từ hai ô:
    - conjunction đúng mà không nối: P2 75,1, FEVER 92,4 (n = 79);
    - one-hop sai mà có nối: P2 73,0, FEVER 77,9 (n = 163).
  - Một điểm chưa giải thích được (A8): ở one-hop sai mà có nối, model vẫn đúng 73–78%, trong khi trên BD chỉ đúng 6–10% và trên K2 nối thẳng chỉ khoảng 15%.
- **Dùng cho paper:**
  - C1: FactKG chỉ còn 383 claim đo được điều gì đó ngoài kết nối.
  - Bảng T2, và mục 3.4 của paper.
- **Còn thiếu:** chạy McNemar giữa P2 và FEVER trên 383 claim (A0); làm A8.

### E14. FOLX-T: train P2 trên FOLX ✅ (một seed)
- **Mục tiêu:** dùng cùng kiến trúc P2 nhưng train trên dữ liệu mà kết nối không làm lộ nhãn, rồi xem thói quen "có nối ⇒ đúng" có còn không.
- **Lý do:**
  - Nếu thói quen biến mất, nguồn gốc là dữ liệu train. Điều này ủng hộ cách sửa bằng dữ liệu (A6).
  - Nếu thói quen vẫn còn, có thể chính bridge đẩy model về phía True.
- **Cấu hình** (theo [PREREG](../fever2026_bridge/results_20261209_folx_train/PREREG.md), sửa ngày 9/12 trước khi chạy):
  - chỉ một lần chạy: P2 bridge5, seed 57;
  - LR 2e-5, batch 32, fp16, LR cập nhật theo từng bước;
  - tối đa 10 epoch, chọn epoch theo dev FOLX, dừng sớm sau 3 epoch không tăng.
- **Ngưỡng đặt trước:**
  - Câu chính: ở nhóm FOL_Quant, nhãn False, lấy chênh lệch tỷ lệ trả lời True giữa có nối và không nối. Chênh ≤ 15 điểm ⇒ thói quen biến mất; ≥ 30 điểm ⇒ thói quen vẫn còn. Chỉ có một seed nên kết quả là tạm thời.
  - Câu phụ: điểm theo từng nhóm, so với BERT trong paper FOLX (70,12); kết quả khi chấm trên FactKG test và K2 (thăm dò).
- **Đã kiểm chứng (9/12):**
  - Quá trình chạy:
    - đầu vào dựng xong lúc 02:05 sáng 9/12;
    - train xong lúc 02:33, mỗi epoch khoảng 3 phút;
    - epoch tốt nhất là 5 (dev 67,82); dừng sớm sau epoch 8.
  - **Câu phụ, điểm trên FOLX test: 68,72%**; BERT trong paper FOLX đạt 70,12.

    | Nhóm | Mình | Paper FOLX |
    |---|---|---|
    | Quant_Free | 81,1 | 92,25 |
    | FOL_Quant | 70,6 | 66,37 |
    | Entity_Comparison | 48,2 | 52,80 |
    | Counting_Quant | 79,4 | 80,43 |
    | Counting_Comparison | 59,2 | 61,42 |

    - Khoảng cách ở Quant_Free chưa giải thích được.
    - Entity_Comparison ở mức đoán ngẫu nhiên với mọi model.
  - **Câu chính (đặt trước), FOL_Quant nhãn False, test:**
    - Tỷ lệ trả lời True là 46,1% khi có nối (n = 336) và 19,2% khi không nối (n = 99).
    - Chênh **26,9 điểm** [17,4; 36,3] ⇒ **"một phần"** theo ngưỡng.
    - Model train trên FactKG, cùng các claim này: P2 46,8–51,8; FEVER 22,5; FEVER đã sửa scheduler 12,8.
  - **Ba điểm làm yếu kết luận** (thấy sau khi có kết quả, nên chỉ là thăm dò):
    1. Cách đo bị lẫn với dạng claim: có nối gần như là "all", không nối gần như là "exist" (xem E11).
    2. Kết quả không ổn định giữa dev và test.
       - Riêng tập dev, model train trên FOLX có chênh −1,3 [−11,5; 8,5], còn P2 train trên FactKG có chênh 34–40.
       - Model train trên FOLX trả lời True cho claim "all" sai ở 25% trên dev nhưng 46% trên test.
    3. So trong cùng nhóm, cùng dạng, cùng nhãn rồi gộp lại, model train trên FOLX chênh +4,2 (False) và +6,1 (True). Con số này thấp hơn P2 train trên FactKG (+8,7 đến +14,6 và +13,4 đến +20,3), và gần mức FEVER.
       - Mức chênh còn lại tập trung ở Quant_Free "and" (+17,6 với False, +19,2 với True). Đây đúng là phần dữ liệu train FOLX có lộ kết nối (A4).
    - Trên claim đúng của FOL_Quant test: +5,3 [−3,3; 15,0], so với P2 train trên FactKG +27 đến +36.
  - **Chấm lại trên FactKG test (thăm dò):**
    - Điểm 70,0: claim đúng 69,8, claim sai 70,1; tỷ lệ trả lời True 49,3%, nên model không lệch về False.
    - Claim sai có nối, tính trên ba nhóm: trả lời True 57,2% khi có nối, 28,2% khi không nối (chênh 29,0). Model train trên FactKG: 23–33% và 3–6% (chênh 21–29).
  - **Chấm trên K2 (thăm dò, nhãn còn tạm):**
    - Model đúng 69,4% trên claim đối chứng, so với P2 39,6 và FEVER 51,8.
    - Nhưng chỉ đúng 71,5% trên claim gốc, so với 98,5 của hai model kia.
    - Tỷ lệ đúng cả cặp (gốc đúng và đối chứng sai): 44,1, so với P2 39,2 và FEVER 50,5.
    - Kết luận: model không sửa được lỗi, nó chỉ nói False nhiều hơn trên K2.
    - Riêng các claim đối chứng thay ngày sinh và năm sinh (n = 21), model đúng 80–82%, trong khi model train trên FactKG đúng 0–10%.
  - Nguồn: `results_20261209_folx_train/` (`folx_train_analyze.py`, `folx_train_summary.txt`, `out/pred/`, `logs/`).
- **Đọc kết quả:**
  - Theo ngưỡng đặt trước, kết luận là "một phần", và chỉ có một seed.
  - Cách đo sạch hơn (so trong cùng dạng claim) cho thấy P2 phụ thuộc vào kết nối ít hơn khi dữ liệu train ít thưởng cho kết nối. Điều này ủng hộ giả thuyết thói quen đến từ dữ liệu, không đến từ bản thân đầu vào bridge. Nhưng đây là phân tích thăm dò.
  - Nếu cần chắc hơn: thêm seed 43 và 44 (mỗi seed khoảng 30 phút GPU), và đặt trước cách đo trong cùng dạng claim. Chỉ làm khi bạn yêu cầu.
- **Dùng cho paper:** bằng chứng phụ cho C5. Đây không phải phép can thiệp sạch, vì FOLX khác FactKG ở nhiều mặt. Phép can thiệp sạch là A6.

---

## 3. Lập luận

### 3.1 Chuỗi luận điểm

Mỗi bước dựa trên bước trước và trên bằng chứng ghi bên cạnh. Bước nào gãy thì các bước sau phải thu hẹp lại.

| # | Luận điểm | Bằng chứng | Trạng thái |
|---|---|---|---|
| L1 | FactKG xác nhận claim sai bằng **khoảng cách** trên KG | FactKG §3.1.1, §3.3 (trích nguyên văn) | ✅ |
| L2 | Vì vậy kết nối gần như là nhãn, trên 76% test | E3, E13 | ✅ |
| L3 | Phần các model tìm path tăng thêm trên leaderboard chỉ bằng một bit kết nối | E5, E6, E13 | ✅ |
| L4 | Verifier train trên FactKG nhận claim sai khi entity có nối | E10, E11; E9 ⏳; cơ chế ở E7 | ✅ / ⏳ |
| L5 | Benchmark được dựng như vậy vì claim sai có nối khó xác nhận là sai | E8; A1b | ⏳ |
| L6 | Lỗi đi theo cách tạo claim sai bằng thay entity, không chỉ riêng FactKG | E11; A4 | ⏳ |
| L7 | Train thêm các claim sai có nối đã được xác nhận thì sửa được lỗi mà không mất điểm FactKG | A6 | ⬜ |
| L8 | Benchmark nên báo baseline chỉ dùng kết nối, và nên xác nhận claim sai bằng quan hệ một giá trị thay cho khoảng cách | L2–L7 | ⬜ |

- **Nếu L7 thất bại:** paper vẫn đứng được nhờ L1–L6 và L8, nhưng chỉ còn là chẩn đoán cộng tập đối chứng, đóng góp nhỏ hơn.
- **Nếu L5 thất bại** (người chấm không đồng ý với nhãn): C3 rơi; C2 dựa vào BD và FOLX.
- **Nếu L4 chỉ đúng với BERT** (A5 cho thấy PGR không bị lừa): thu hẹp kết luận về các verifier được fine-tune (mục 3.3, R4).

### 3.2 Đánh đổi giữa "chắc chắn sai" và "có nối"

Phần này biến quan sát "FactKG có lỗi" thành một ý có ích cho những người dựng benchmark khác.

**Vấn đề**
- Khi tạo claim sai tự động, phải bảo đảm claim đó thật sự sai.
- KG không đầy đủ, nên "không có cạnh" không có nghĩa là sai.
- FactKG giải quyết bằng khoảng cách: entity thay vào ở quá xa thì gần như chắc chắn không liên quan, nên claim chắc chắn sai (99,4%).
- FactKG viết rõ mục đích này: *"To select ẽ that is irrelevant to C"* và *"In order to ensure that the label of the substituted sentence C̃ is Refuted"*.
- Nhưng chính khoảng cách đó làm lộ nhãn.

**Các cách tạo claim sai, xếp theo "dựa vào đâu để biết claim là sai"**

| Cách tạo | Biết là sai nhờ | Tỷ lệ chắc chắn sai | Tỷ lệ claim sai có nối (≤ 2 bước) | Nguồn |
|---|---|---|---|---|
| FactKG, thay entity ngoài 4 bước | khoảng cách | 99,4% (1.000 mẫu, người chấm của FactKG) | conjunction 1,5%, multi-hop 3,7% | FactKG §3.3; E13 |
| FactKG one-hop (trộn thay relation và thay entity) | thay relation thì hai entity vẫn giữ nguyên | nằm trong con số 99,4% | 19,1% | E13 |
| FOLX "and", thay bằng entity không nối với triple gốc | không có cạnh trực tiếp | không báo riêng | 10,3% | E11 |
| K2 multi-hop, thay entity mà vẫn nối | không có gì để dựa (claim dạng "có ai đó…") | 20–63% (Claude đọc) | 100% (theo thiết kế) | E8 |
| K2 chủ thể có tên, quan hệ một giá trị | mỗi chủ thể chỉ có một giá trị | khoảng 85% (Claude; chờ người chấm) | 100% | E8 |
| BD, đổi nơi sinh ↔ nơi mất | quan hệ một giá trị | chưa tự kiểm (dataset đã được dùng nhiều năm) | 100% (nối thẳng) | E10 |
| FOLX đếm, so sánh | phép tính trên KG | công thức chạy trên KG khớp nhãn 100% | Count_Quant 100%, Entity_Comp 99,7%, Count_Comp 24,4% | E11 |

**Đọc bảng**
- Những cách xác nhận claim sai **không** dựa vào khoảng cách (quan hệ một giá trị, phép tính) cho ra claim sai có nối.
- Những cách dựa vào khoảng cách, hoặc chọn entity không liên quan, cho ra claim sai không nối.
- Dòng FOLX "and" cho thấy không cần đến quy tắc 4 bước: chỉ cần thay bằng một entity không liên quan là đa số claim sai đã không nối (chỉ 10,3% có nối).
- Lý do có thể là hai entity lấy ngẫu nhiên trên DBpedia hiếm khi nằm trong 2 bước của nhau. Ý này cần đo trực tiếp (A11).

**Nguyên tắc rút ra** (là giả thuyết, sẽ kiểm chứng ở A1b và A6): xác nhận claim sai bằng **tính một giá trị của quan hệ**, hoặc bằng phép tính, chứ không bằng khoảng cách. Cần ba điều kiện:
1. quan hệ gần như chỉ có một giá trị trong KG (≥ 90% chủ thể có đúng một giá trị);
2. chủ thể được nêu tên, không phải "có ai đó";
3. entity thay vào nối với chủ thể qua một quan hệ **không đồng nghĩa** với quan hệ trong claim.

**Giới hạn, phải nói thẳng trong paper**
- Nguyên tắc này không áp dụng được cho quan hệ nhiều giá trị (diễn viên của một phim, các đội từng chơi…).
- Nó cũng không áp dụng được cho claim dạng tồn tại kiểu multi-hop của FactKG.
- Với các loại này, khi KG không đầy đủ, hiện chưa có cách tự động xác nhận claim là sai. Đó là giới hạn của chính bài toán, không phải của bộ lọc.

**Khác gì HeaRT** (Li et al. 2023, bài toán link prediction)
- HeaRT cũng thấy mẫu âm lấy ngẫu nhiên nằm xa trong graph, nên một heuristic đếm láng giềng chung đã giải được benchmark. Họ đề xuất dùng mẫu âm khó.
- Nhưng trong link prediction, một mẫu âm khó mà thật ra đúng chỉ là một chút nhiễu.
- Trong kiểm chứng sự thật, đó là **nhãn sai**.
- Vì vậy ở bài toán của ta, mẫu âm khó phải đi kèm một cách xác nhận nó là sai. Đây là phần ta thêm vào so với HeaRT.

### 3.3 Phản biện mạnh nhất và cách trả lời

**R1. "Điều này hiển nhiên, suy ra được từ quy tắc 4 bước."**
- Trả lời: đoán được, nhưng chưa ai đo.
  - (i) FactKG viết điều ngược lại: *"difficult to solve without reasoning over the knowledge graph"* (§5).
  - (ii) FactKG báo baseline chỉ dùng claim (65,20), nhưng không báo baseline chỉ dùng cấu trúc graph.
  - (iii) FEVER 2026 thấy số thành phần liên thông là feature mạnh nhất, nhưng hiểu đó là tính chất của bài toán.
  - (iv) Có hai điều không suy ra được từ quy tắc: phần tăng trên leaderboard chỉ bằng một bit, và model mang thói quen này sang dữ liệu khác.
- Bằng chứng: E3, E6, E10, E11.
- Rủi ro còn lại: K4 chưa xong (A7).

**R2. "Không nối ⇒ sai là suy luận đúng."**
- Trả lời: đồng ý, và paper nói rõ điều này. Lỗi nằm ở chiều ngược lại: có nối ⇒ đúng. K3, BD và FOLX đo đúng chiều này.
- Bằng chứng: E9–E11.

**R3. "Tập đối chứng khác miền: câu theo mẫu, có câu đọc kỳ."**
- Trả lời:
  - Claim gốc vẫn đúng ≥ 98% khi đầu vào được dựng lại.
  - BD dùng câu theo mẫu mà claim đúng vẫn đạt 90–95%.
  - FOLX là văn bản tự nhiên do nhóm khác viết.
- Bằng chứng: E9–E11.
- Rủi ro còn lại: cần A1; cần sửa các câu kỳ (A3).

**R4. "Chỉ thử với BERT."**
- Trả lời: đúng ở thời điểm này. A5 sẽ chạy PGR.
  - Prompt của FOLX Prover (Hình 5 trong paper FOLX; cùng nhóm tác giả với PGR, cùng cách làm) có hàm `PREDICATE` kiểm tra đúng triple `(relation, e1, e2)`.
  - Nếu PGR vượt qua phép thử, kết luận thu hẹp về verifier được fine-tune. Khi đó paper thêm được một điểm: leaderboard FactKG xếp model không kiểm tra quan hệ cao hơn model có kiểm tra.
- Bằng chứng: A5, A10.
- Rủi ro còn lại: chi phí API.

**R5. "Cách sửa chỉ học thuộc kiểu thay thế."**
- Trả lời: giữ lại một phần quan hệ không dùng khi train và đo riêng trên phần đó; đo thêm trên BD và FOLX.
- Bằng chứng: A6.

**R6. "Một seed, mẫu nhỏ."**
- Trả lời:
  - E5, E6, E10 đã có 3 seed.
  - K3 cần A2.
  - Khoảng tin cậy tính bằng bootstrap theo fact.
  - K2 cần mở rộng.
- Bằng chứng: A2, A3.
- Rủi ro còn lại: K2 mới có 104 fact.

**R7. "Tập test đã bị xem nhiều lần."**
- Trả lời:
  - Luật được đóng băng trên dev và chạy trên test đúng một lần.
  - Các phân tích sau trên test chỉ đọc lại dự đoán có sẵn, và được ghi là thăm dò.
  - Tập đối chứng dựng từ dev.
  - Cách sửa sẽ được chọn trên dev, rồi chạy test và nửa khoá đúng một lần.
- Bằng chứng: E3, E13.
- Rủi ro còn lại: phải giữ kỷ luật này tới cuối.

**R8. "Lỗi scheduler làm baseline sai."**
- Trả lời: đã sửa và chạy lại; kết luận không đổi.
- Bằng chứng: E4.

**R9. "Ngay trong FactKG, ở one-hop sai mà có nối model vẫn đúng 73–78%. Vậy model có kiểm tra quan hệ."**
- Trả lời: có thể model chỉ học thuộc những cặp thay relation đã gặp khi train. A8 sẽ so sánh cặp đã gặp với cặp chưa gặp.
- Bằng chứng: E13, A8.
- Rủi ro còn lại: nếu ở cặp chưa gặp model vẫn đúng ≥ 75%, C2 phải thu hẹp.

**R10. "Nhãn do LLM gán"** (lỗi M1 trong danh mục lỗi của ARR).
- Trả lời: Claude chỉ được dùng để lọc. K3 chưa được báo là kết quả chính thức khi chưa có hai người chấm và hệ số κ.
- Bằng chứng: A1.

### 3.4 Ranh giới phát biểu

**Sẽ nói:**
- Cách FactKG tạo claim sai làm kết nối dự đoán được nhãn ở ba nhóm one-hop, conjunction và multi-hop.
- Verifier BERT train trên FactKG (đầu vào one-hop hoặc có bridge) nhận claim sai khi entity có nối, trên ba bộ dữ liệu.
- Lỗi xuất hiện ở hai dataset khi claim sai được tạo bằng thay entity. Phải có kết quả A4 mới viết chắc.
- Sau A6: train thêm claim sai có nối đã xác nhận làm giảm lỗi [số].

**Không nói:**
- Mọi verifier trên KG (LLM, sinh chương trình) đều mắc lỗi này, trừ khi A5 cho thấy vậy.
- FactKG vô dụng. Hai nhóm existence và negation không bị luật chi phối (luật chỉ đúng 47,59 và 31,20).
- Tập đối chứng là một benchmark.
- P2 là đóng góp, hay model "suy luận nhiều bước".
- Quan hệ nhân quả ("dữ liệu gây ra thói quen") khi chưa có A6.

---

## 4. Câu hỏi nghiên cứu và ngưỡng

Mỗi câu hỏi viết theo thẻ câu hỏi của bộ skill: giả thuyết đối thủ, phép thử phân biệt, kết quả bác bỏ, kết quả không kết luận được. Ngày ghi trong ngoặc là ngày đặt ngưỡng.

**RQ1 (đo lường). Bao nhiêu phần nhãn của FactKG đoán được chỉ từ kết nối?** ✅
- Đối thủ: kết nối chỉ tương quan yếu với nhãn, model dùng nhiều thông tin khác. Nếu vậy, luật sẽ thấp hơn model rõ rệt.
- Phép thử (23/11): đóng băng luật, chạy test một lần. HYBRID ≥ 94,5 ⇒ xác nhận; < 93 ⇒ xem lại.
- Kết quả: HYBRID 95,16 (3 seed: 95,06 ± 0,09) ⇒ xác nhận.

**RQ2 (cơ chế). Verifier train trên FactKG có kiểm tra quan hệ không?**
- Ba giả thuyết: H1, model dựa vào kết nối; H2, model kiểm tra quan hệ; H3, tập đối chứng dựng sai.
- Ngưỡng (25/11): trên claim sai có nối, P2 ≤ 60% ⇒ H1; ≥ 85% ⇒ H2; ở giữa ⇒ tách theo quan hệ. H3 bị loại nếu người chấm đồng ý ≥ 90% với nhãn sai.
- Kết quả: BD 9,8 ± 0,5 ⇒ H1 ✅. K3 39,6 ⇒ H1 ⏳ (còn chờ kiểm tra H3).
- **RQ2b (đặt 9/12, làm ở A8).** Câu hỏi: ngay trong FactKG, model có kiểm tra quan hệ không, hay chỉ học thuộc các cặp quan hệ đã gặp?
  - Cách làm: trong FactKG dev, lấy các claim one-hop sai mà entity nối thẳng. Mỗi claim có một cặp (quan hệ claim nêu, quan hệ thật nối hai entity). Chia claim theo cặp này đã gặp hay chưa gặp trong các claim sai có nối của train.
  - Cặp chưa gặp đúng ≤ 50%, trong khi cặp đã gặp đúng ≥ 80% ⇒ model học thuộc cặp, không kiểm tra quan hệ nói chung.
  - Cặp chưa gặp đúng ≥ 75% ⇒ model có kiểm tra quan hệ trong miền FactKG. Khi đó thất bại ở BD và K2 phải giải thích cách khác, và C2 thu hẹp.
  - Các trường hợp còn lại ⇒ không kết luận.

**RQ3 (tổng quát). Lỗi có đi theo cách tạo claim sai bằng thay entity không?**
- Ngưỡng (5/12), trên FOLX test, mọi claim có cặp entity: luật ≥ 85% ⇒ lặp lại; ≤ 65% ⇒ riêng FactKG.
  - Kết quả 56,1 ⇒ riêng FactKG, xét trên toàn bộ dataset ✅.
- **Đặt 9/12 (A4), trên dữ liệu chưa nhìn:** các claim "and" của Quant_Free trong tập **train** FOLX.
  - Luật ≥ 85% ⇒ lỗi do thay entity lặp lại.
  - Luật ≤ 65% ⇒ con số 89,7% trên dev + test là do may.
  - Ở giữa ⇒ lặp lại một phần.
  - **Kết quả (9/12): 89,5%** (n = 2.244) ⇒ lỗi do thay entity lặp lại ✅ (E11, A4).

**RQ4 (họ phương pháp). Phương pháp sinh chương trình có mắc lỗi này không?** ⬜ (A5)
- Ngưỡng (9/12): chạy PGR trên K2 và BD.
  - Chỉ đọc kết quả nếu PGR đúng ≥ 80% trên claim gốc. Nếu không, PGR chỉ đơn giản là yếu.
  - Trên claim sai có nối, PGR ≥ 85% ⇒ PGR có kiểm tra quan hệ, và kết luận của paper thu hẹp về verifier fine-tune.
  - PGR ≤ 60% ⇒ lỗi chung cho cả hai họ phương pháp.
  - Ở giữa ⇒ tách theo quan hệ.

**RQ5 (can thiệp). Thêm claim sai có nối đã xác nhận vào dữ liệu train có sửa được lỗi không?** ⬜ (A6)
- Ngưỡng (9/12; cụ thể hoá ngưỡng trong báo cáo 2/12). So với baseline dùng cùng công thức train, tính trung bình 3 seed:
  - Nửa khoá của K2 tăng ≥ 20 điểm và FactKG test giảm ≤ 0,5 điểm ⇒ sửa được.
  - Trên các quan hệ được giữ lại, không dùng khi train: tăng ≥ 10 điểm ⇒ model không chỉ học thuộc quan hệ.
  - BD và FOLX: chỉ báo cáo, không đặt ngưỡng.

**RQ6 (nguồn gốc). Thói quen có biến mất khi dữ liệu train không thưởng cho nó không?** ✅ một seed (E14)
- Ngưỡng (9/12, theo PREREG): ở FOL_Quant, nhãn False, chênh lệch tỷ lệ trả lời True giữa có nối và không nối. Chênh ≤ 15 ⇒ thói quen biến mất; ≥ 30 ⇒ vẫn còn.
- **Kết quả (9/12):** chênh 26,9 [17,4; 36,3] ⇒ **một phần**. P2 train trên FactKG có chênh 47–52 trên cùng các claim. Cách đo này lẫn với dạng claim ("all" và "exist"), và dev cho kết quả khác test (−1,3). Xem E14.

---

## 5. Khung paper

Thứ tự viết theo bộ skill:
1. Phương pháp và Kết quả trước, viết từ file kết quả.
2. Sau đó tới Mở đầu và Related work.
3. **Tiêu đề và tóm tắt viết cuối cùng**, và không tóm tắt những gì chưa chạy.

### 5.1 "Hợp đồng" của paper

- **Lĩnh vực:** NLP, kiểm chứng sự thật trên KG; phương pháp đánh giá.
- **Câu hỏi chính:** RQ2. RQ1 làm tiền đề; RQ3–RQ5 là phần mở rộng.
- **Phát biểu trung tâm:** FactKG xác nhận claim sai bằng khoảng cách, nên kết nối thay được nhãn, và verifier train trên FactKG học thói quen "có nối ⇒ đúng".
- **Phạm vi có bằng chứng:**
  - KG: DBpedia 2015.
  - Dữ liệu: FactKG, BD, FOLX.
  - Model: BERT-base (đầu vào one-hop và có bridge); thêm PGR nếu A5 xong.
- **Giới hạn phải nêu:**
  - tập đối chứng dựng từ dev;
  - KG không đầy đủ;
  - dùng `Entity_set` vàng; chưa thử entity do model tự nhận diện;
  - chỉ tiếng Anh;
  - chỉ một họ model, cho tới khi có A5 và A10.

### 5.2 Tiêu đề (không đặt tên kêu)

1. *Linked Means True? Graph Connectivity as a Label Shortcut in Knowledge-Graph Fact Verification* (đề xuất)
2. *Distance-Based Negatives Let Graph Connectivity Predict FactKG Labels*
3. *Valid but Too Easy: Certifying Refuted Claims for Knowledge-Graph Fact Verification*
4. *Connectivity Is Not Verification: A Label Shortcut in FactKG and How to Build Linked Negatives*: tên cũ. Kiểu câu "X is not Y" hay bị công cụ chống văn AI đánh dấu.

### 5.3 Tóm tắt (bản nháp)

Số đã đo được ghi thẳng. Chỗ trong ngoặc vuông là số còn chờ việc ghi kèm.

> FactKG is a standard benchmark for verifying claims against a knowledge graph. To make its refuted claims certainly false, it replaces an entity with one that lies more than four hops from the other entities of the claim. We show that this lets graph connectivity predict the label. On the three claim types built by substitution (76% of the test set), the claim entities are linked within two hops for 95.2% of supported claims and 6.4% of refuted ones, and a rule with no learned parameters is 94.4% accurate. Added to a one-hop BERT verifier, the rule matches a verifier retrained with multi-hop paths (95.06 ± 0.09 vs. 95.00 ± 0.31 over three seeds), and it adds nothing to that verifier. Verifiers trained on FactKG accept false claims whose entities are linked: they reject only 6–10% of the false claims in an external birth-place/death-place dataset and [x–y]% of [N] human-validated contrast claims [A1–A3]. On Fact-FOLX-KG the rule reaches only 56.1%, but 89.5% on the training claims built by entity substitution, a threshold set in advance (89.7% on dev and test). Linked negatives are hard to certify: for multi-hop claims, whose bridge entity is not named, [at most 63%] of linked substitutions are false [A1b], while restricting substitution to near-functional relations with a named subject gives [z]% valid negatives [A1]. Training with these negatives [raises contrast-set accuracy by … points and changes FactKG accuracy by …] [A6]. We recommend that knowledge-graph verification benchmarks report a connectivity-only baseline and certify refuted claims through functional relations rather than graph distance.

### 5.4 Từng mục

Độ dài ước tính cho bài ACL long 8 trang. "Người đọc phải tin" là điều mục đó cần thuyết phục được người đọc.

**§1 Introduction** (khoảng 1 trang)
- Người đọc phải tin: điểm FactKG hiện nay không cho biết verifier có kiểm tra quan hệ hay không.
- Đoạn 1: kiểm chứng trên KG; FactKG là benchmark chuẩn; các phương pháp gần đây báo phần tăng chủ yếu ở multi-hop (Opsahl 2024, FEVER 2026, KG-GPT, PGR, ClaimPKG, DARE, TrustFV).
- Đoạn 2: quy tắc tạo claim sai (trích §3.1.1), và vì sao câu hỏi "có đường nối ngắn không?" thay được câu hỏi "claim có đúng không?". Nói cho công bằng: "không nối ⇒ sai" là suy luận đúng; vấn đề là claim sai gần như không bao giờ có nối.
- Đoạn 3: tóm tắt bằng chứng: luật một bit; HYBRID bằng P2; luật không thêm gì cho P2.
- Đoạn 4: model học được gì (BD, FOLX, tập đối chứng).
- Đoạn 5: vì sao benchmark được dựng như vậy (sự đánh đổi), và nguyên tắc rút ra.
- Đoạn 6: C1–C5, mỗi ý trỏ tới một mục và một bảng.

**§2 Related work** (khoảng 0,75 trang)
- Kiểm chứng trên KG: FactKG (cùng baseline GEAR), KG-GPT, FactGenius, Opsahl 2024, FEVER 2026, ClaimPKG, PGR, DARE, TrustFV, Fact-FOLX-KG.
- Path-based fact checking: Ciampaglia et al. 2015, PredPath 2016, Knowledge Stream 2017. Bridge chính là ý này, nên không nhận là mới.
- Artifact của dataset và contrast set:
  - baseline chỉ dùng hypothesis trong NLI (Gururangan et al. 2018, Poliak et al. 2018);
  - HANS (McCoy et al. 2019);
  - baseline chỉ dùng claim trong FEVER (Schuster et al. 2019);
  - contrast set (Gardner et al. 2020);
  - dữ liệu phản thực (Kaushik et al. 2020);
  - khử thiên lệch bằng một model chỉ học thiên lệch (Clark et al. 2019, Utama et al. 2020).
- Mẫu âm dễ trong học trên KG:
  - rò rỉ qua quan hệ ngược ở FB15k và WN18 (Toutanova & Chen 2015, Dettmers et al. 2018);
  - YAGO3-TC (Pezeshkpour et al. 2020), CoDEx (Safavi & Koutra 2020), HeaRT (Li et al. 2023).
- Hệ kiểm chứng KG không phân biệt quan hệ: BD (Syed et al. 2018).
- Thêm một bảng nhỏ, mỗi bài gần nhất một dòng: trùng gì, khác gì, hệ quả. Các bài gần nhất: FEVER 2026, Schuster 2019, HeaRT 2023, BD 2018, FOLX 2026.

**§3 The connectivity shortcut in FactKG** (khoảng 1,25 trang)
- Người đọc phải tin: trên 76% test, kết nối gần như là nhãn, và điều này giải thích phần tăng của các model tìm path.
- 3.1 Cách FactKG tạo claim sai (trích §3.1.1, 3.1.2, 3.1.4, 3.3).
- 3.2 Đặc trưng kết nối:
  - chỉ tính từ `Entity_set` và DBpedia, không dùng nhãn hay `Evidence`;
  - bốn lớp: nối thẳng, nối qua 2 bước, chỉ nối qua 3 bước, không nối.
- 3.3 Kết quả: T1, T2, F1.
- 3.4 FactKG còn đo được gì: 383 claim có kết nối ngược với nhãn; kết quả theo ô (E13).

**§4 What FactKG-trained verifiers learn** (khoảng 1,25 trang)
- Người đọc phải tin: model học "có nối ⇒ đúng", và mang thói quen này sang dữ liệu khác.
- 4.1 Ghép luật vào checkpoint (T3).
- 4.2 Che tên quan hệ (E7).
- 4.3 Dữ liệu ngoài: BD (T4); "linked effect" trên FOLX (T5).
- 4.4 Phản ví dụ ngay trong FactKG (E13, A8).

**§5 Linked negatives: validity versus hardness** (khoảng 1,25 trang)
- Người đọc phải tin ba điều: claim sai có nối thì khó xác nhận; quan hệ một giá trị giúp xác nhận được; và trên những claim này, model thất bại.
- 5.1 Vì sao FactKG dùng khoảng cách (trích nguyên văn).
- 5.2 Các lần thử với multi-hop (bảng v1–v5), và độ hợp lệ do người chấm đo cho ba cách tạo claim (A1b).
- 5.3 Bộ sinh dùng quan hệ một giá trị (7 điều kiện).
- 5.4 Người chấm (A1): mức đồng thuận, κ, các loại lỗi.
- 5.5 Thống kê tập đối chứng; phần phát triển và phần khoá (T6).
- 5.6 Kết quả (T7): FEVER và P2 (3 seed), HYBRID, PGR; tỷ lệ cặp claim mà cả hai đều đúng.

**§6 Beyond FactKG** (khoảng 0,5 trang)
- FOLX, chia theo nhóm và theo liên từ.
- Kết quả của A4 (ngưỡng đặt trước).
- BD.

**§7 Training with certified linked negatives** (khoảng 1 trang)
- Công thức train và baseline dùng cùng công thức.
- Các quan hệ được giữ lại để đo.
- So sánh tùy chọn với cách giảm trọng số mẫu, dùng luật làm model thiên lệch.
- Bảng T8.

**§8 Recommendations** (khoảng 0,25 trang)
- Báo baseline chỉ dùng kết nối, và tỷ lệ có nối theo từng nhãn.
- Xác nhận claim sai bằng quan hệ một giá trị.
- Công bố tập đối chứng theo cặp.

**Limitations**
- Tập đối chứng dựng từ dev, vì test không có `Evidence`.
- KG không đầy đủ.
- Dùng `Entity_set` vàng.
- Chỉ tiếng Anh, chỉ DBpedia 2015.
- Chỉ BERT-base.
- Claude được dùng để lọc nhãn trước khi người chấm.
- K2 chưa có claim multi-hop.
- FOLX-T chỉ có một seed.

**Ethics và giấy phép**
- FactKG dùng giấy phép CC BY-NC-SA 4.0, nên tập đối chứng cũng phải theo giấy phép này.
- Kiểm tra giấy phép của FOLX và BD.
- Ghi rõ người chấm là ai, có được trả công không.
- Khai báo việc dùng AI (Claude lọc nhãn, hỗ trợ viết) theo quy định của nơi nộp.

**Phụ lục của paper**
- Trích nguyên văn FactKG; tham số bridge.
- Mọi seed và mọi lần chạy, kể cả lần hỏng; số lần mỗi tập test được chấm.
- Lỗi scheduler.
- Code và tập đối chứng.

### 5.5 Bảng và hình

| # | Nội dung | Số | Nguồn / việc |
|---|---|---|---|
| T1 | Các hệ thống × 5 nhóm claim, trên test | ✅ (bản nháp dưới đây) | E3, E5 |
| T2 | Tỷ lệ có nối theo nhóm × nhãn, và độ chính xác của luật (test) | ✅ (dưới đây) | E13 |
| F1 | P(SUPPORTED) theo lớp kết nối, nhóm multi-hop | dev ✅: nối thẳng 80,7 / 2 bước 72,7 / chỉ 3 bước 16,1 / không nối 0,5; test ⬜ | A0 |
| T3 | Ghép luật vào checkpoint: mức chênh, p, tỷ lệ trùng với luật | ✅ | E6 |
| T4 | BD theo checkpoint; claim sai có cạnh ngược | ✅ | E10 |
| T5 | FOLX: luật theo nhóm và theo liên từ (cả train, A4); "linked effect" trong cùng dạng claim, theo checkpoint, có cả P2 train trên FOLX | ✅ | E11, A4, E14 |
| T6 | Tập đối chứng: thống kê, mức đồng thuận của người chấm | ⏳ | A1, A3 |
| T7 | Trên tập đối chứng: claim gốc / claim đối chứng / cặp mà cả hai đều đúng | ⏳ | E9, A2, A5 |
| T8 | Cách sửa: FactKG test, nửa khoá của K2, các quan hệ giữ lại, BD, FOLX | ⬜ | A6 |

**T1 (test; FEVER, P2, HYBRID lấy trung bình 3 seed, kèm độ lệch chuẩn của overall):**

| System | One-hop | Multi-hop | Conj. | Exist. | Neg. | Overall |
|---|---:|---:|---:|---:|---:|---:|
| Claim-only BERT (FactKG paper) | 69.64 | 70.06 | 63.31 | 61.84 | 63.62 | 65.20 |
| One-hop BERT (FEVER) | 95.56 | 80.40 | 96.37 | 97.43 | 91.17 | 92.24 ± 0.42 |
| Bridge BERT, retrained (P2) | 96.34 | 93.76 | 96.23 | 96.44 | 90.97 | 95.00 ± 0.31 |
| RULE, no parameters | 91.33 | 93.97 | 96.61 | 47.59 | 31.20 | 80.72 |
| HYBRID = FEVER + RULE | 95.47 | 93.79 | 96.61 | 97.43 | 91.10 | 95.06 ± 0.09 |

Nguồn: `results_20261201_fever_seeds/fever_seeds_summary.txt`, `results_20261201_s44/seeds_summary.txt`, `results_20261117/connectivity_test_K1.json`. Các phương pháp LLM đã công bố đặt ở dòng tham chiếu (phụ lục A.1), có ghi chú rằng giao thức khác nhau.

**T2 (test, tính từ E13):**

| Nhóm | Claim đúng | Có nối | Claim sai | Có nối | Luật đúng |
|---|---:|---:|---:|---:|---:|
| One-hop | 1.061 | 99,7% | 853 | 19,1% | 91,33 |
| Conjunction | 1.358 | 94,2% | 1.711 | 1,5% | 96,61 |
| Multi-hop | 962 | 91,8% | 912 | 3,7% | 93,97 |
| **Ba nhóm** | 3.381 | **95,2%** | 3.476 | **6,4%** | **94,41** |

### 5.6 Đóng góp ↔ bằng chứng (1-1)

| Đóng góp | Mục paper | Bảng, hình | Thí nghiệm |
|---|---|---|---|
| C1 | §3 | T1, T2, F1, T3 | E3, E5, E6, E13 |
| C2 | §4, §5.6 | T3, T4, T5, T7 | E7, E9, E10, E11, A2, A5, A8 |
| C3 | §5 | T6, T7 | E8, A1, A1b, A3 |
| C4 | §6 | T5 | E11, A4 |
| C5 | §7, §8 | T8 | A6, E14 |

### 5.7 Nguồn gốc các thành phần

| Thành phần | Loại | Gốc |
|---|---|---|
| BERT đọc quan hệ one-hop | dùng lại | Opsahl 2024; code của FEVER 2026 |
| Lấy bridge | điều chỉnh | path-based fact checking (Ciampaglia et al. 2015 và các bài sau) |
| Luật kết nối, HYBRID | tự đề xuất; là công cụ chẩn đoán, không phải phương pháp | — |
| Bộ sinh claim đối chứng | tự đề xuất; ý tưởng contrast set lấy từ Gardner et al. 2020 | — |
| "Linked effect" | tự đề xuất (là một chỉ số) | — |
| Cách sửa | điều chỉnh: tăng cường dữ liệu bằng mẫu âm khó | Kaushik et al. 2020; CoDEx; HeaRT |

### 5.8 Ghi chú quan sát (không dùng làm bằng chứng)

- Điểm multi-hop trên FactKG của các phương pháp LLM và sinh chương trình:
  - KG-GPT 62,61; FOLX Prover 71,97; PGR 73,14 (bảng 10 của FOLX, chạy DeepSeek);
  - DARE 77,28; TrustFV 88,14; GEAR 68,84.
- Các model biết kết nối: P2 93,76; HYBRID 93,79; luật một mình 93,97.
- Chênh lệch này bị nhiễu bởi nhiều yếu tố: train có giám sát trên 86 nghìn claim so với few-shot, cỡ model, chất lượng truy xuất. Vì vậy chỉ dùng nó làm lý do để chạy A5.
- Chương trình kiểu PGR kiểm tra đúng triple có tên quan hệ, nên có thể ít mắc lỗi kết nối hơn. Đây mới là giả thuyết; phải đọc code PGR để chắc.

---

## 6. Việc còn lại

**A0. Bổ sung số cho §3–4** (CPU, vài phút)
- Tính lại F1 trên test.
- Chạy McNemar giữa P2 và FEVER trên 383 claim có kết nối ngược nhãn, cho từng seed.
- Không đặt ngưỡng (chỉ mô tả).

**A1. Người chấm nhãn K2** (khoảng 45 phút mỗi người)
- Trả lời câu hỏi: H3 có bị loại không.
- Hai người chấm độc lập file `K2_ANNOTATION_100.csv`. Đo mức đồng thuận với nhãn "sai", và hệ số κ giữa hai người.
- Ngưỡng: đồng ý ≥ 90% ⇒ dùng K2; thấp hơn ⇒ sửa bộ sinh.

**A1b. Đo sự đánh đổi bằng người** (nên làm; khoảng 1,5 giờ mỗi người; làm sau A1)
- Hai người ở A1 chấm thêm 100 claim thay thế kiểu FactKG (lấy từ dev) và 100 claim K2 multi-hop (bản v3 hoặc v5), trộn ngẫu nhiên.
- Mục đích: số liệu đánh đổi ở §5 đo bằng người chấm, không phải bằng Claude.
- Không đặt ngưỡng: báo tỷ lệ kèm khoảng tin cậy.

**A2. Chấm K2 bằng mọi checkpoint** (GPU, khoảng 15 phút)
- Các checkpoint: P2 seed 43, 44 và bản sửa scheduler; FEVER seed 43, 44 và bản sửa; HYBRID.
- Mục đích: có trung bình ± độ lệch chuẩn cho K3.
- Ngưỡng: H1/H2 như RQ2, áp lên trung bình của P2.

**A3. Mở rộng K2** (CPU trên GPU-03, cần đủ RAM để nạp KG; làm sau A1)
- Mục tiêu: khoảng tin cậy ±5 điểm. Cần khoảng 300 fact, gấp 3 lần hiện nay.
- Nếu dev không đủ: lấy thêm từ một phần train, và bỏ phần đó ra khỏi dữ liệu train của cả baseline lẫn cách sửa.
- Chia theo fact: 1/3 để phát triển, 2/3 khoá lại.
- Sửa các câu đọc kỳ.
- Chỉ thêm claim multi-hop nếu ≥ 85% chắc chắn sai trên 50 claim đọc thử.

**A4. Luật kết nối trên tập train FOLX** ✅ 9/12: 89,5% ⇒ lỗi lặp lại (xem E11)
- Trả lời RQ3, trên dữ liệu chưa nhìn: các claim "and" của Quant_Free.
- Ngưỡng: ≥ 85% ⇒ lỗi lặp lại; ≤ 65% ⇒ không lặp lại.

**A5. PGR trên K2 và BD** (API; cần bạn chọn)
- Dùng code công khai của PGR, chạy DeepSeek như paper FOLX.
- Chạy trên K2 (222 claim đối chứng + 130 claim gốc) và BD (386 claim).
- Trả lời RQ4, ngưỡng như RQ4.

**A6. Cách sửa** (GPU khoảng 10–16 giờ; làm sau A1 và A3). Chi tiết ở dưới, trả lời RQ5.

**A7. K4 đầy đủ** (1–2 ngày)
- Đọc toàn văn FEVER 2026, DARE, MHGCI, ClaimPKG, PGR.
- Kiểm tra khoảng 30 paper mà Semantic Scholar còn thiếu.
- Tìm thêm với từ khoá khác: "shortcut", "spurious", "artifact", "negative sampling", "graph distance".
- Nếu có bài đã nêu lỗi này ⇒ C1 thu hẹp thành "đo và chỉ ra hệ quả".

**A8. Giải thích con số 73–78% ở E13** (CPU)
- Trả lời RQ2b trên dev.
- Lấy quan hệ claim nêu từ `Evidence`; cần kiểm tra claim sai có `Evidence` không.
- Lấy quan hệ thật từ subgraph one-hop đã có, không cần nạp KG.
- Đọc phụ lục FactKG về các nhóm quan hệ được dùng khi thay relation.

**Các việc tùy chọn**
- **A9:** train FEVER one-hop trên FOLX để so với BERT 70,12 của paper FOLX. Chỉ làm khi bạn yêu cầu; cần GPU; làm sau E14.
- **A10:** thử một encoder khác (DeBERTa-v3-base) trên FactKG, K2 và BD, để trả lời phản biện "chỉ có BERT". Cần GPU; làm sau A6.
- **A11:** đo trên DBpedia tỷ lệ cặp entity ngẫu nhiên cùng loại nối được trong ≤ 2 bước. Câu hỏi: nếu thay entity mà không khớp kết nối, có phải mặc định sẽ ra claim sai không nối? Cần CPU và đủ RAM để nạp KG.

**A6 chi tiết**
1. Chạy bộ sinh K2 trên claim đúng one-hop và conjunction của **train** để tạo claim sai có nối. Bộ sinh được đóng băng: không sửa sau khi thấy kết quả.
2. Trước khi train, chọn ngẫu nhiên khoảng 30% quan hệ (seed cố định) và bỏ chúng khỏi dữ liệu thêm vào. Các claim K2 có những quan hệ này tạo thành phần "quan hệ giữ lại".
3. Train P2 (và FEVER) theo công thức của E14: batch 32, fp16, LR 2e-5, LR cập nhật theo từng bước, tối đa 10 epoch. Baseline dùng cùng công thức nhưng không thêm claim. Mỗi bên chạy 3 seed.
4. Chọn epoch trên FactKG dev và phần phát triển của K2. Sau đó chạy FactKG test, nửa khoá của K2, BD và FOLX đúng **một lần**.
5. Tùy chọn (A6b): giảm trọng số các mẫu train mà luật đoán đúng, tức dùng luật làm model thiên lệch như Clark et al. 2019. Nếu A6b không sửa được mà A6 sửa được, đó là bằng chứng rằng FactKG thiếu dữ liệu, chứ không chỉ là model bị lệch.

**Thứ tự đề xuất**
1. Tuần này: A0, A1 (và A1b nếu có người chấm), A2, A8 (A4 đã xong 9/12). Các việc này đều rẻ, và mỗi việc có thể làm gãy hoặc thu hẹp một luận điểm.
2. Làm song song: A7.
3. Sau A1: A3, rồi A6.
4. A5: khi bạn chọn được API.
5. A9–A11: tùy thời gian.

**Pre-mortem: các kiểu thất bại**

| Kiểu thất bại | Phép thử phát hiện sớm | Hướng xoay |
|---|---|---|
| Người chấm không đồng ý (< 90%) | A1 | Sửa bộ sinh. C2 dựa vào BD và FOLX. C3 rút về số đo đánh đổi của A1b |
| Đã có người công bố lỗi kết nối | A7 | C1 thu hẹp thành "đo và hệ quả"; giữ C2–C5 |
| PGR không bị lừa (≥ 85%) | A5 | Thu hẹp về verifier fine-tune; nêu việc leaderboard xếp sai thứ tự |
| Model có kiểm tra quan hệ ngay trong miền FactKG (RQ2b: cặp chưa gặp ≥ 75%) | A8 | C2 thu hẹp: model chỉ thất bại khi quan hệ nối gần nghĩa hoặc khi dữ liệu ngoài miền |
| Cách sửa không đạt ngưỡng | A6 | Báo kết quả âm; thử A6b. Paper còn lại chẩn đoán và tập đối chứng |
| Tập train FOLX không lặp lại lỗi (≤ 65%) | A4 | C4 thu về "riêng FactKG"; bỏ phát biểu tổng quát |

**Phép thử trong 1–2 ngày có thể giết hướng này:** A1 + A8 + A4 (A4 đã qua, 9/12). Cả ba đều rẻ, và mỗi việc nhắm vào một luận điểm trung tâm.

**Mức sẵn sàng theo nơi nộp** (nhận định, không phải xác suất):

| Nơi | Cần có | Đang thiếu |
|---|---|---|
| Workshop (FEVER) | C1, C2 với BD và FOLX | Gần đủ. Lưu ý: nếu workshop có kỷ yếu, bài sau phải mở rộng đáng kể |
| Findings hoặc tạp chí Q1 | C1–C4, C5 có kết quả; A1, A2, A5, A7 | A1, A2, A3, A5, A6, A7 |
| Main conference hoặc TACL | Như trên, thêm A10 và phân tích kỹ cách sửa | Thêm A10, A6b |

---

## 7. Nơi nộp

Hạng thay đổi theo năm. Phải kiểm tra trên scimagojr.com và CFP hiện hành trước khi chọn.

- **Tạp chí thường được xếp Q1 trong mảng này:** Information Processing & Management, Knowledge-Based Systems, Expert Systems with Applications, IEEE TKDE, TACL. PredPath (2016), một bài trong related work, đăng ở KBS.
- **Hội nghị:** ACL và EMNLP (main hoặc Findings) xếp hạng CORE A*/A, không xếp theo Q.
- **Workshop FEVER:** call 2026 nhận bài long 8 trang và short 4 trang, bắt buộc có mục Limitations. Chưa thấy call 2027.

Reviewer Q1 sẽ kiểm tra:
1. Có baseline đơn giản nhất chưa (luật, HYBRID, chỉ dùng claim).
2. Có ít nhất hai dataset, hoặc một tập đánh giá độc lập.
3. Có nhiều seed, khoảng tin cậy, kiểm định theo cặp.
4. Test chỉ chạy một lần.
5. Có ablation cho từng thành phần.
6. Related work có đủ dòng path-based fact checking và dòng nghiên cứu artifact.

---

## 8. Không làm, không nói

**Về P2 và kết quả**
- Không nhận P2 là SOTA. Không dùng 95,34 làm số chính; dùng 95,00 ± 0,31.
- Không dùng tên "Missing Bridges, Not Missing Reasoning", và không viết "BERT biết suy luận 2 bước".
- Không so "BERT hơn DARE" như một đóng góp: BERT train trên 86 nghìn claim, còn DARE là zero-shot.

**Về cách làm**
- Không chỉnh bridge, luật hay ngưỡng theo test, kể cả việc "không chèn bridge cho negation". Mọi lựa chọn làm trên dev, test chỉ chạy một lần.
- Không thêm module cho có vẻ phức tạp; module nào cũng phải có ablation.
- Không dựng một benchmark mới đầy đủ.
- Không coi nhãn của Claude là nhãn vàng khi chưa có người chấm.

**Về trích dẫn và phát biểu**
- Không nói "chưa ai công bố" khi chưa xong A7.
- Không trích nhãn `substitution` của FOLX: nhãn này có ở cả claim đúng lẫn claim sai, và paper không định nghĩa nó.

**Giữ lại từ bản 10/11**
- Không lấy conjunction theo từng vế làm câu chuyện chính.
- Không coi ERNet là bước tiếp theo.
- Không chỉnh `walkN` hay K theo test.
- Không tái lập DARE làm baseline chính, vì repo của họ chưa có code.

---

## Phụ lục A. Bản đồ paper

### A.1 Các phương pháp trên FactKG

| Phương pháp | Loại | Overall | Multi-hop | Nguồn, ghi chú |
|---|---|---:|---:|---|
| BERT chỉ đọc claim | baseline của FactKG | 65,20 | 70,06 | FactKG |
| GEAR | baseline của FactKG | 77,65 | 68,84 | FactKG; bảng 10 của FOLX |
| KG-GPT | LLM, 12-shot | 77,43 | 62,61 | bảng 10 của FOLX (DeepSeek) |
| FOLX Prover | sinh chương trình | 80,93 | 71,97 | bảng 10 của FOLX |
| PGR | sinh chương trình | 84,18 (paper PGR báo 86,82 với GPT-4o) | 73,14 | bảng 10 của FOLX (DeepSeek) |
| DARE | agent, zero-shot | 88,12 | 77,28 | DARE 2026 |
| TrustFV | LLM + KG-Trie | 90,07 ± 1,6 | 88,14 | TrustFV 2026 |
| BERT one-hop (FEVER 2026) | fine-tune | 92,68 | — | Upadhyay et al. 2026 |
| BERT + subgraph (Opsahl) | fine-tune | 93,49 | — | Opsahl 2024 (1 lần chạy, LR 5e-5) |
| FEVER (ta tái lập) | fine-tune | 92,24 ± 0,42 | 80,40 | E5 |
| P2 | fine-tune + bridge | 95,00 ± 0,31 | 93,76 ± 0,68 | E5 |
| HYBRID | FEVER + luật | 95,06 ± 0,09 | 93,79 ± 0,03 | E5 |
| RULE | không học | — | 93,97 | E3 |

- Nếu lấy bảng theo nhóm của DARE và TrustFV nhân với `n`, chỉ được 87,82 và 88,83, thấp hơn số tổng họ báo. Khi so sánh nên dùng số theo nhóm và ghi chú điểm này.
- ClaimPKG chỉ test trên 2.000 claim lấy mẫu, nên không đưa vào bảng.

**Bài học từ các paper này (bản 10/11):**
- DARE và TrustFV được nhận dù thấp hơn 93,49. Lý do: họ thắng trong nhóm baseline mà họ chọn, và có điểm mạnh khác ngoài accuracy. Cả hai đều không trích dẫn Opsahl hay FEVER 2026.
- Paper không có model mới vẫn có giá trị (FEVER 2026, *More Evidence Is Not Always More Support* 2026), miễn là câu hỏi rõ ràng và phép đo có kiểm soát.

### A.2 Bài gần nhất (đã đọc phần liên quan)

**FactKG** (Kim et al., ACL 2023)
- Làm gì: dựng dataset; claim sai tạo bằng thay entity nằm ngoài 4 bước.
- Giới hạn liên quan:
  - chỉ kiểm tra nhãn có còn đúng không (99,4%), không kiểm tra tín hiệu cấu trúc;
  - báo baseline chỉ dùng claim, nhưng không báo baseline chỉ dùng graph.

**Opsahl** (FEVER 2024)
- Làm gì: BERT + subgraph một bước, đạt 93,49.
- Giới hạn liên quan:
  - chỉ một lần chạy, không có dataset thứ hai;
  - dùng `Entity_set` vàng;
  - tự nêu multi-hop là nhóm yếu nhất.

**FEVER 2026** (Upadhyay et al.)
- Làm gì: nghiên cứu phân tích. BERT đạt 92,68, XGBoost 66,54.
- Giới hạn liên quan:
  - Feature mạnh nhất của XGBoost là số thành phần liên thông (0,211, bảng 9). Họ gọi đây là *"the single most decisive signal for fact verification in this domain"*, nhưng không nối nó với cách sinh dữ liệu.
  - Feature của họ chỉ nhìn subgraph one-hop. Trên dev, một luật một bit đã đạt 81,79 overall.

**ClaimPKG** (Findings ACL 2025)
- Làm gì: một LLM nhỏ sinh pseudo-subgraph.
- Giới hạn liên quan: chỉ test trên 2.000 claim lấy mẫu; không có baseline BERT one-hop; không báo phương sai.

**PGR, DARE, TrustFV**
- Làm gì: sinh chương trình / agent / ràng buộc path.
- Giới hạn liên quan: đều tìm path trên KG, nhưng chưa ai tách riêng phần lợi đến từ kết nối.

**Fact-FOLX-KG** (Hao & Wu, ACL 2026; cùng nhóm tác giả với PGR)
- Làm gì: dataset 43.821 claim, thêm lượng từ, phép đếm và phép so sánh; đề xuất FOLX Prover.
- Giới hạn liên quan: động cơ là độ biểu đạt (∨, ∀, đếm, so sánh); paper không nhắc tới rò rỉ qua kết nối.

**BD** (Syed et al., CIKM 2018)
- Làm gì: triple về nơi sinh và nơi mất; claim sai vẫn có quan hệ giữa hai entity.
- Giới hạn liên quan: là tiền lệ cho lỗi "chỉ kiểm tra có quan hệ", nhưng ở các hệ thống thế hệ trước, không phải verifier neural trên FactKG.

### A.3 Cần đọc (chưa đọc toàn văn; chỉ trích dẫn sau khi đọc)

| Ưu tiên | Paper | Vì sao |
|---|---|---|
| 1 | Schuster et al. 2019, *Towards Debiasing Fact Verification Models* (EMNLP) | Mẫu chuẩn của dạng paper "dataset có artifact + tập test đối xứng"; reviewer sẽ so với bài này |
| 1 | Gardner et al. 2020, *Evaluating Models' Local Decision Boundaries via Contrast Sets* (Findings EMNLP) | Phương pháp contrast set |
| 1 | Li et al. 2023, *Evaluating Graph Neural Networks for Link Prediction: Current Pitfalls and New Benchmarking* (NeurIPS) | Cùng cơ chế ở link prediction (HeaRT); mục 3.2 phân biệt ta với bài này |
| 1 | Toutanova & Chen 2015 (FB15k-237); Dettmers et al. 2018 (WN18RR) | Benchmark KG bị một luật đơn giản giải được vì cách dựng; tiền lệ gần nhất về hình thức |
| 1 | Gururangan et al. 2018 (NAACL); Poliak et al. 2018 (*SEM) | Baseline chỉ dùng một phần đầu vào trong NLI. Khuyến nghị baseline chỉ dùng kết nối của ta đi theo mẫu này |
| 1 | Safavi & Koutra 2020 (CoDEx, EMNLP); Pezeshkpour et al. 2020 (YAGO3-TC, AKBC) | Ở bài toán triple classification, mẫu âm ngẫu nhiên quá dễ |
| 2 | McCoy et al. 2019 (HANS, ACL); Geirhos et al. 2020 (*Shortcut learning*) | Khung khái niệm về "đường tắt" |
| 2 | Kaushik et al. 2020 (ICLR); Clark et al. 2019 (EMNLP); Utama et al. 2020 (ACL) | Hai kiểu sửa để so sánh ở §7: dữ liệu phản thực, và khử thiên lệch bằng model thiên lệch |
| 2 | Ciampaglia et al. 2015 (PLoS ONE); Shi & Weninger 2016, PredPath (KBS); Shiralkar et al. 2017, Knowledge Stream (ICDM) | Dòng nghiên cứu "path giữa hai entity ⇒ độ đúng". Bridge phải trích dẫn dòng này |
| 2 | KG-GPT (Findings EMNLP 2023); FactGenius (FEVER 2024) | Baseline LLM có code |
| 2 | *Evidence Absence Is Not Evidence Insufficiency: Diagnosing NEI Construction Artifacts* (Findings 2026) | Artifact do cách sinh dữ liệu, ở FEVER dạng văn bản |
| 2 | HoVer (Findings EMNLP 2020) | Claim sai 4-hop cũng được tạo bằng thay entity: cần xem có cùng loại lỗi không |
| 3 | GraphCheck (2025), Causal Walk (AAAI 2024), CrossAug (CIKM 2021), Counterfactual Debiasing (ACL 2023) | Các cách khử thiên lệch cho fact verification |
| 3 | Akrami et al. 2020 (SIGMOD); KGQAGen-10k (2025) | Rò rỉ trong benchmark KG completion; nguồn claim đa bước trên Wikidata |

---

## Phụ lục B. Bảng theo nhóm, test (từ bản 10/11)

| Nhóm (n) | BERT chỉ đọc claim | R3/V4 | R3/V4 + walk5 | BERT one-hop 10 epoch | DARE | TrustFV |
|---|---:|---:|---:|---:|---:|---:|
| One-hop (1.914) | 69,64 | 91,64 | 91,95 | 95,51 | 94,44 | 89,13 |
| Existence (870) | 61,84 | 94,94 | 95,17 | 97,36 | 95,23 | 96,00 |
| Multi-hop (1.874) | 70,06 | 81,16 | 81,54 | 80,68 | 77,28 | 88,14 |
| Conjunction (3.069) | 63,31 | 84,03 | 85,76 | 97,13 | 87,58 | 87,12 |
| Negation (1.314) | 63,62 | 88,43 | 88,81 | 91,63 | 88,89 | 88,63 |
| Overall (9.041) | 65,20 | 86,74 | 87,55 | 92,60 | 88,12 | 90,07 |

- Ở multi-hop, evidence one-hop chỉ thêm 10,6 điểm so với chỉ đọc claim; ở các nhóm khác nó thêm 26–36 điểm. Multi-hop chính là chỗ bridge, và cùng với nó là thông tin kết nối, tạo ra khác biệt.
- `walk5` được chọn sau khi đã nhìn test nhiều lần, nên chỉ dùng để tham khảo.

## Phụ lục C. Lỗi scheduler và các ghi chú kỹ thuật

**Lỗi scheduler (phát hiện 24/11)**
- `train.py` gọi `scheduler.step()` mỗi epoch một lần.
- Trong khi đó `run_stuff.py` tạo `get_linear_schedule_with_warmup(warmup=50, total=len(loader)*n_epochs)`, tức lịch LR được tính theo từng bước (batch).
- Hệ quả đo được:
  - LR bằng 0 suốt epoch 1. Dev sau epoch 1 chỉ đạt 51,56% (log của P2), ngang đoán ngẫu nhiên.
  - Từ epoch 2 tới epoch 10, LR chỉ tăng từ 2% lên 18% của 5e-6.
  - Code gốc `fever2026_official/upstream/train.py:161` cũng mắc lỗi này.
- Bản sửa:
  - [`patch_train_scheduler.py`](../fever2026_bridge/patch_train_scheduler.py), bật bằng `SCHED_FIX=1` trong `run_p2.sh`;
  - cờ `--sched_per_step` trong code Kaggle.
- Kết quả sau khi sửa: xem E4. Paper nêu lỗi này ở phụ lục; đây là lỗi kỹ thuật, không phải phát hiện khoa học.

**Ghi chú kỹ thuật khác**
- 51% đầu vào test bị cắt ở 512 token (FEVER 2026, bảng 5).
- `kg.py` chỉ giữ một tail ngẫu nhiên cho mỗi cặp entity–relation, và không đặt seed khi dựng subgraph. Vì vậy phải giữ nguyên file subgraph giữa các lần chạy.
- Đầu vào dựng lại cho K3 khớp 128–130/130 dự đoán trên claim gốc.

## Phụ lục D. Dùng bộ research-skill

**Gap là gì.** Một câu hỏi là gap khi thoả cả ba điều kiện:
1. quan trọng: trả lời xong thì người khác phải đổi cách làm hoặc cách đánh giá;
2. chưa có lời giải: đã tìm kỹ mà chưa ai trả lời;
3. trả lời được: có thí nghiệm khả thi cho kết quả khác nhau tùy giả thuyết nào đúng.

Không phải gap:
- "chưa ai chạy X trên Y";
- lỗi trong baseline của chính mình;
- hơn SOTA vài phần mười, nằm trong nhiễu seed.

Phát hiện của paper thuộc loại `evaluation_validity_gap: shortcut_exploitation`. Bộ skill xếp loại này là "bền", vì nó không biến mất khi model lớn hơn.

**Mượn flow của người khác là hợp lệ** khi thoả bốn điều kiện:
1. trích dẫn flow gốc;
2. mỗi lần chỉ đổi một thứ và đo riêng phần tăng của nó;
3. dùng cùng giao thức;
4. không đặt tên mới cho việc ghép hai thứ có sẵn.

**Cài đặt**
- Script tìm kiếm cần `pip install defusedxml pypdf`.
- PyMuPDF bị Windows Application Control chặn, nên dùng `pypdf`.
- Thư mục `research-skill/` là một repo git riêng; không `git add` nó.

**Semantic Scholar API key**
- Key nằm ở `C:\Users\admin\.s2_key`, ngoài repo.
- Nạp cho từng lệnh bằng `export S2_API_KEY=$(cat ~/.s2_key)`.
- Không dán key vào chat, vào repo hay vào ghi chú.

**Lệnh** (chạy từ `research-skill/research-scientist/`)

| Bước | Lệnh | Ra gì |
|---|---|---|
| Tìm rộng | `scripts/search_papers.py "<chủ đề>" --known-source-id arxiv=2305.06590 --out x.json --compact` | Danh sách paper đã khử trùng |
| Bài trích dẫn FactKG | `scripts/citation_trails.py <OpenAlex ID>`, rồi `scripts/citation_graph.py --seeds ...` | Mọi bài trích dẫn, và các cụm đồng trích dẫn |
| Đọc toàn văn | `scripts/resolve_fulltext.py`, `scripts/extract_pdf_blocks.py`, `scripts/local_evidence.py --question "..."` | Câu trả lời có trích nguồn, hoặc `ABSTAIN` |
| Kiểm gap | `scripts/gap_pipeline.py --target-venue-tier q1_or_tier_a --subfield-preset nlp_llm --strict-triage` | Gap sống sót, hoặc mã lý do bị loại |
| Thẻ câu hỏi | `scripts/check_question_card.py question_card.json` | Kiểm 18 trường của một RQ |
| So với bài gần nhất | `scripts/compare_scorecards.py --strict-related-panel --min-related 3` | Điểm /10, neo vào ≥ 3 bài gần nhất |
| Khi viết | `scripts/humanizer_lint.py draft.md --strict`; `scripts/check_manuscript_ledger.py --ledger ledger.json --manuscript draft.md` | Dấu hiệu văn AI; kiểm mọi con số đều trỏ về file kết quả |

## Phụ lục E. Các hướng cũ (10/11) và kết cục

| Hướng | Nội dung | Kết cục |
|---|---|---|
| A. Cổng định tuyến BERT + R3/V4 | Chuyển sang R3/V4 cho claim cần nhiều bước | Không làm. HYBRID thực chất là một cổng định tuyến bằng luật, và nó cho thấy cổng như vậy chỉ chuyển thông tin kết nối |
| B. Verifier dư | Một nhánh nhỏ đọc path để sửa logit của BERT | Bỏ |
| C. Đưa path bắc cầu vào BERT | Dùng phần token đang bị cắt | Đã làm (P1, P2); trở thành đối tượng nghiên cứu |
| D. Trạng thái bằng chứng của từng mắt xích | Phân biệt cầu đúng relation, cầu sai relation, không thấy cầu | Chưa làm. Có thể thành cách sửa ở mức model nếu sửa bằng dữ liệu (A6) chưa đủ |
| E. Chỉ gọi LLM cho câu khó | Cân bằng chất lượng và chi phí | Bỏ |
| F. Chẩn đoán bằng can thiệp vào evidence | Xem model dựa vào relation, entity hay vị trí | Thành lõi của paper (K1, K5, K3) |
| G. Audit nhãn FactKG | Ước lượng tỷ lệ lỗi nhãn | Chuyển thành người chấm tập đối chứng (A1, A1b) |
| H. KG không đầy đủ | Phân biệt "chưa thấy" với "bị bác bỏ" | Để cho paper sau; liên quan trực tiếp tới giới hạn ở mục 3.2 |
| I. Fact-FOLX-KG | Dataset thứ hai | Đã làm (E11, E14, A4) |
| J. Chỉ đuổi SOTA | Vượt 93,49 | Dừng |

## Phụ lục F. Số liệu lịch sử

### F.1 Các cấu hình cũ (test, 9.041 claim)

Các dòng dưới đây không phải cùng một phép so sánh có kiểm soát. Xem thêm [báo cáo 2/9](báo%20cáo%202_9.md) và [báo cáo 14/10](báo%20cáo%2014_10.md).

| Cấu hình | One-hop | Multi-hop | Conjunction | Existence | Negation | Overall |
|---|---:|---:|---:|---:|---:|---:|
| E0 Concat, top-5 | 84,22 | 68,84 | 85,08 | 89,08 | 84,35 | 81,80 |
| E2b Pair + Attention, retrieval cũ | 91,12 | 71,18 | 82,82 | 94,37 | 87,98 | 83,69 |
| R3 Full + V4 | 91,64 | 81,16 | 84,03 | 94,94 | 88,43 | 86,74 |
| R3 + V4 + walk5 (thăm dò) | 91,95 | 81,54 | 85,76 | 95,17 | 88,81 | 87,55 |
| R3 Full + V5 sparse ERNet, seed 42 | 86,15 | 62,81 | 79,77 | 92,99 | 86,99 | 79,92 |
| BERT one-hop 5 epoch | 91,22 | 79,14 | 95,05 | 86,32 | 74,73 | 87,15 |
| BERT one-hop 10 epoch | 95,51 | 80,68 | 97,13 | 97,36 | 91,63 | 92,60 |

Bảng đầy đủ (R1, R2, V2, V3) xem bằng `git show 31c045a:"ý tưởng + thực nghiệm/DINH_HUONG_PAPER_20261110.md"`.

### F.2 Luật kết nối trên dev (23/11)

| Hệ thống (dev) | One-hop | Multi-hop | Conjunction | Existence | Negation | Overall |
|---|---:|---:|---:|---:|---:|---:|
| FEVER tái lập | 94,46 | 77,36 | 95,95 | 96,77 | 91,29 | 90,06 |
| P2 bridge5 | 95,68 | 93,90 | 97,34 | 97,53 | 89,10 | 94,92 |
| RULE | 87,12 | 94,71 | 96,97 | 51,94 | 31,04 | 81,79 |
| RULE, đảo nhãn nếu claim có từ phủ định | 86,77 | 94,37 | 96,69 | 51,72 | 68,54 | 86,94 |
| HYBRID | 94,50 | 94,57 | 96,90 | 96,77 | 91,29 | 94,99 |
| Cây quyết định độ sâu 8, 12 đặc trưng cấu trúc (5-fold CV) | 87,12 | 95,95 | 97,78 | 58,71 | 28,85 | 82,54 |

- HYBRID trên dev:
  - sửa được 960 câu FEVER sai, trong đó 751 câu là multi-hop;
  - làm hỏng 306 câu FEVER đúng;
  - ròng tăng 654 câu.
- Tỷ lệ có nối trên dev (claim sai lấy những claim có tag `substitution`):
  - multi-hop: claim đúng 92,4% (n = 1.819), claim sai 2,5% (n = 1.729);
  - conjunction: 95,7% (n = 1.916) và 1,5% (n = 2.388);
  - one-hop: 99,3% (n = 1.299) và 25,4% (n = 1.245).
- Multi-hop dev có kết nối ngược nhãn:
  - có nối nhưng sai (n = 50): FEVER 70,0, P2 70,0;
  - không nối nhưng đúng (n = 138): FEVER 75,4, P2 51,4.

---

## Nguồn

**FactKG:** [arXiv 2305.06590](https://arxiv.org/abs/2305.06590). Các câu trích lấy từ bản HTML v2; phải đối chiếu số trang với bản ACL Anthology trước khi nộp.
- §3.1.1: *"ẽ is outside 4-hops from all entities in C on DBpedia"*; *"To select ẽ that is irrelevant to C"*; *"In order to ensure that the label of the substituted sentence C̃ is Refuted"*.
- §3.3: 1.000 claim, hai người chấm, 99,4%.
- §4.3.1: baseline chỉ dùng claim có thể *"exploit structural patterns in the generated claims"*.
- §5: *"the claims in our dataset are difficult to solve without reasoning over the knowledge graph"*.

**Các paper khác**
- Opsahl 2024: [arXiv 2408.07453](https://arxiv.org/abs/2408.07453); [code](https://github.com/Tobias-Opsahl/Fact-or-Fiction).
- FEVER 2026, Upadhyay et al.: [ACL Anthology](https://aclanthology.org/2026.fever-1.3/), bảng 5, bảng 9, mục 12.
- [PGR](https://aclanthology.org/2025.findings-emnlp.293/); [DARE](https://aclanthology.org/2026.findings-emnlp.1315/); [TrustFV](https://aclanthology.org/2026.findings-emnlp.726/); [ClaimPKG](https://aclanthology.org/2025.findings-acl.274/); [More Evidence Is Not Always More Support](https://aclanthology.org/2026.findings-emnlp.747/).
- Fact-FOLX-KG: [ACL 2026](https://aclanthology.org/2026.acl-long.1230/); dữ liệu ở [github.com/hydragon/FOLX](https://github.com/hydragon/FOLX). Cách tạo claim sai ở mục 4.1; số trên FactKG theo nhóm ở bảng 10; prompt của FOLX Prover ở Hình 5.
- BD: Syed, Röder, Ngonga Ngomo, CIKM 2018, [doi:10.1145/3269206.3269308](https://doi.org/10.1145/3269206.3269308). Câu trích lấy từ HybridFC ([arXiv 2409.06692](https://arxiv.org/abs/2409.06692), mục 5.1). Dữ liệu ở [github.com/ltphen/favel](https://github.com/ltphen/favel), thư mục `Datasets/BPDP`.
- [Call for Papers FEVER](https://fever.ai/workshop.html).

**Kết quả trong repo** (thư mục `fever2026_bridge/`)
- K1: `results_20261117/connectivity_test_K1.json`; script `connectivity_probe.py`.
- Scheduler: `results_20261128_fix_s57/`.
- Seed: `results_20261127_s43/`; `results_20261201_s44/` (`seeds_summary.txt`, `rule_on_checkpoints.txt`); `results_20261201_fever_seeds/`.
- K5: `results_20261130_k5/`.
- K2, K3: `results_20261130_k2/named/`.
- BD: `results_20261201_bd/`.
- FOLX: `results_20261205_folx/`.
- K4: `results_20261201_k4/`.
- E13: `results_20261209_cells/`.
- E14: `results_20261209_folx_train/`.
