# Báo cáo 2/12/2026: FactKG đang đo "có đường nối", chưa đo "kiểm chứng"

*Bản ngắn để đọc trong buổi họp. Số liệu đầy đủ, cách làm và hạn chế nằm ở [báo cáo 2_12 - chi tiết.md](báo%20cáo%202_12%20-%20chi%20tiết.md). Định hướng và khung paper (bản gộp 9/12) ở [DINH_HUONG_VA_KHUNG_PAPER.md](DINH_HUONG_VA_KHUNG_PAPER.md).*

*Cập nhật 5/12: thêm FEVER seed 43, 44 (dòng 9) và kết quả BD (dòng 10). Cập nhật 8/12: thêm Fact-FOLX-KG (dòng 11).*

## Tóm tắt

1. **FactKG có lỗi trong cách tạo dữ liệu.** Với claim True, các entity có đường nối ngắn trên DBpedia. Claim False được tạo bằng cách thay một entity bằng entity nằm "ngoài 4 bước", nên gần như không có đường nối. Một luật không dùng model, "có nối ⇒ True", ghép vào FEVER đạt **95,06 ± 0,09%** trên test (3 seed). P2 trung bình 3 seed đạt **95,00 ± 0,31**, tức là không hơn.
   - Trên **Fact-FOLX-KG** (dataset KG thứ hai), luật chỉ đạt **56%**, nên theo ngưỡng đặt trước lỗi này **gắn với cách FactKG tạo claim sai**, không phải chung cho mọi dataset KG. Riêng phần FOLX được dựng **y như FactKG** (claim "and" lấy từ WebNLG, claim sai tạo bằng thay entity), luật lại đạt **89,7%** (FactKG: 86,0%). Đây là phân tích thêm, chưa đặt ngưỡng trước.
2. **Model train trên FactKG học theo lỗi này, và đã được xác nhận trên một bộ dữ liệu do người khác dựng.**
   - Trên 222 claim sai nhưng vẫn có đường nối do mình tự dựng (K2), P2 chỉ đúng **39,6%**, FEVER đúng **51,8%**. Kết quả này còn tạm thời, chờ người chấm nhãn.
   - Trên bộ **BD** (CIKM 2018, claim sai tạo bằng cách đổi nơi sinh thành nơi mất), P2 chỉ đúng **9,8 ± 0,5%** claim sai (3 seed), FEVER đúng **5,7%**. Khi đầu vào có sẵn cạnh `deathPlace` mà claim nói "sinh ở", cả hai model đúng **1/157**.
   - Trên **Fact-FOLX-KG**, model train trên FactKG vẫn bám theo kết nối. Ở nhóm FOL_Quant, đáp án của P2 trùng với luật (68–72%) nhiều hơn trùng với nhãn đúng (56–59%). Với cùng nhãn False, P2 trả lời True nhiều hơn **41–44 điểm** khi các entity có nối.
3. **Hệ quả:** P2 không thể trình bày như một phương pháp SOTA. Paper nên chuyển sang hướng *chẩn đoán lỗi của benchmark, dựng tập đánh giá mới, rồi đề xuất cách train để sửa*, và kiểm chứng trên ít nhất một dataset khác.

## 1. Các thí nghiệm đã làm

| # | Thử gì | Để làm gì | Kết quả chính | Rút ra |
|---|---|---|---|---|
| 1 | **P0:** tái lập FEVER (BERT đọc các quan hệ one-hop) | Có baseline đúng như paper | Test 92,60 (paper báo 92,68). Yếu nhất là multi-hop: 80,68 | Baseline đáng tin |
| 2 | **P2:** thêm bridge (đường nối 2–3 bước giữa các entity), train lại | Cải thiện multi-hop | Test 95,34; multi-hop tăng 12,9 điểm | Có tăng, nhưng chưa rõ vì sao |
| 3 | **K1:** luật một bit "các entity nối được trong ≤ 2 bước ⇒ True", không dùng model | Xem điểm của P2 có thật sự cần suy luận không | FEVER + luật đạt 95,16, ngang P2 (p = 0,48) | FactKG để lộ nhãn qua kết nối |
| 4 | **Sửa lỗi LR, chạy 3 seed** | Loại trừ khả năng do lỗi code hoặc do may mắn với seed | P2 đạt 95,00 ± 0,31; con số 95,34 là seed tốt nhất. Sửa LR không làm điểm tăng. P2 vẫn hơn FEVER (p < 1e-12) | P2 hơn FEVER là thật, nhưng không hơn luật |
| 4b | **Ghép luật vào các checkpoint** (FEVER: seed 57/43/44 và sửa LR; P2: seed 57/43/44 và sửa LR) | Xem luật thêm được gì cho từng model | FEVER + luật: **+2,5 đến +3,3** điểm test (FEVER sửa LR + luật = **95,39**, cao nhất). P2 + luật: −0,2 đến +0,4, không có ý nghĩa ở seed nào | Phần P2 hơn FEVER gần như trùng với thông tin "có nối hay không" |
| 5 | **K5:** che tên quan hệ trong bridge | Xem P2 có đọc quan hệ không | Multi-hop dev giảm 4–8 điểm | Có đọc, nhưng chủ yếu để loại đường nối vô nghĩa |
| 6 | **K2:** tự dựng claim sai nhưng vẫn có đường nối | Tạo đúng loại claim mà FactKG không có | 222 claim từ 104 fact (one-hop và conjunction) | Đang chờ người chấm 100 claim |
| 7 | **K3:** cho FEVER và P2 làm bài trên tập K2 | Phép thử quyết định, ngưỡng đặt trước: P2 ≤ 60% ⇒ model dựa vào kết nối | P2 đúng 39,6, FEVER 51,8. Khi entity nối thẳng với nhau, cả hai còn khoảng 15%. Claim về ngày sinh: 0/11 | Model gần như không phân biệt quan hệ (tạm thời) |
| 8 | **K4 (một phần):** quét 130 paper trích dẫn FactKG | Xem đã có ai công bố lỗi này chưa | Chưa thấy bài nào | Chưa đủ để khẳng định đây là phát hiện mới |
| 9 | **FEVER thêm seed 43, 44** | Để HYBRID có trung bình ± độ lệch chuẩn như P2 | FEVER 92,24 ± 0,42 → cộng luật **95,06 ± 0,09**. P2 95,00 ± 0,31. HYBRID và P2 không khác nhau ở seed nào (p = 0,48 / 0,53 / 0,43) | Luật làm điểm gần như hết dao động theo seed; P2 không hơn luật |
| 10 | **BD:** chạy 6 checkpoint (không train lại) trên 386 claim BD | Kiểm tra K3 bằng bộ dữ liệu do người khác dựng | Claim sai: P2 **9,8 ± 0,5%**, FEVER 5,7%, các checkpoint khác 7–10%. Claim đúng: 90–95% | **Xác nhận H1 độc lập.** Model không phân biệt "sinh ở" với "mất ở" |
| 11 | **Fact-FOLX-KG** (ACL 2026): đo luật kết nối, rồi chạy 6 checkpoint (không train lại) trên 12.069 claim dev + test | (a) Lỗi kết nối có lặp lại ở dataset thứ hai không; (b) model có bám kết nối trên dữ liệu mới không | (a) Luật đạt **56,1%** trên test (FactKG: 86,0%). Riêng phần dựng giống FactKG (claim "and" của nhóm Quant_Free): **89,7%**. (b) Model tổng ~54–55% (bình thường, vì FOLX có claim đếm và so sánh chưa từng gặp). Nhưng claim sai có nối ở FOL_Quant: P2 chỉ đúng **27–34%**, FEVER 46–48% | (a) Theo ngưỡng đặt trước: **lỗi riêng của FactKG**, gắn với cách tạo claim sai bằng thay entity. (b) Model vẫn **"có nối ⇒ True"**, P2 rõ hơn FEVER |

## 2. Kết luận

Nhận xét của bạn là đúng. Trong FactKG, claim True có đường nối, còn claim False gần như không có. Vì vậy chỉ cần kiểm tra "có nối hay không" là đạt khoảng 95%, và mọi model tìm được đường nối (bridge, path, subgraph) đều hưởng lợi.

- **Nói cho công bằng:** "không nối thì False" là suy luận hợp lệ. Lỗi nằm ở chỗ benchmark **không có** claim False nào có đường nối, nên không phân biệt được một verifier thật với một bộ kiểm tra kết nối.
- **Hệ quả cho P2:** bộ research-skill có một bước kiểm tra "phương án đơn giản nhất" (Parsimony Gate). P2 không qua được bước này, vì một luật không cần train cho kết quả ngang P2 trung bình. Do đó P2 không còn là đóng góp phương pháp.
- **P2 học được gì từ bridge (nói chính xác):** P2 hơn FEVER chủ yếu nhờ biết **các entity có đường nối hay không**. P2 **có** đọc tên quan hệ (K5: che quan hệ thì multi-hop dev giảm 4–8 điểm), nhưng chỉ dùng chúng để **bác bỏ** đường nối vô nghĩa. Với claim True, chỉ cần có nối là đủ. Bằng chứng:
  - Ghép luật vào P2 không tăng điểm (dòng 4b). Ở khoảng 350 claim mà P2 khác luật, P2 đúng khoảng một nửa và luật đúng khoảng một nửa.
  - Trên 79 claim test "có nối nhưng False", P2 đúng 67–76%, không hơn FEVER (67%) bao nhiêu.
  - Khi đường nối **trông hợp lý** mà claim vẫn sai, P2 bị lừa: trên tập K2 chỉ đúng 39,6%.
  - Trên BD, đầu vào có sẵn cạnh `deathPlace` nối người với địa điểm, còn claim nói "sinh ở". P2 vẫn trả lời True ở 156/157 claim.

  Tức là P2 kiểm tra "đường nối có nghĩa không", chứ chưa kiểm tra "đường nối có khớp với quan hệ trong claim không".
- **Hệ quả cho các paper khác:** các phương pháp tìm path trên FactKG (KG-GPT, PGR, ClaimPKG, MHGCI, DARE…) có thể cũng đang hưởng lợi từ lỗi này. Chưa ai tách phần lợi đó ra.
- **BD xác nhận kết quả K3 một cách độc lập.** Tập này do nhóm khác dựng từ 2018, nên không thể bị nghi là "bộ test tự sinh có lỗi". Ngưỡng đặt trước (P2 ≤ 60% trên claim sai ⇒ H1) đạt với khoảng cách rất xa: 9,8%. Hạn chế:
  - BD nhỏ (193 claim sai được chấm, do 20 claim có entity không nằm trong KG của FactKG);
  - claim được chuyển từ triple sang câu theo mẫu ("X was born in Y."), khác văn phong FactKG. Tuy vậy, trên claim đúng các model vẫn đạt 90–95%, nên model hiểu câu mẫu.
- **Fact-FOLX-KG cho hai kết quả** (chi tiết ở mục 5c bản chi tiết):
  - **Lỗi kết nối là của FactKG, không phải của mọi dataset KG.** Trên FOLX, luật "có nối ⇒ True" chỉ đạt 56,1% (ngưỡng đặt trước: ≤ 65% ⇒ riêng FactKG). Phần lớn claim sai của FOLX sai về số đếm hoặc so sánh, entity vẫn nối nhau, nên kết nối không lộ nhãn. Phân tích thêm (chưa đặt ngưỡng trước): nhóm Quant_Free của FOLX có phần claim "and" được dựng **y như FactKG** (lấy từ WebNLG, claim sai tạo bằng cách thay entity, theo mục 4.1.1 của paper FOLX). Trên 874 claim này, luật đạt **89,7%**; tỷ lệ có nối là 89,7% với claim True và 10,3% với claim False, gần như trùng FactKG (88,0% và 15,8%). Như vậy nguyên nhân rất có thể là **cách tạo claim sai bằng thay entity**, chứ không riêng gì FactKG. Paper nên nói chính xác như vậy.
  - **Model train trên FactKG mang thói quen này sang dataset mới.** Ở nhóm Quant_Free (giống FactKG nhất), claim đúng mà không nối thì model chỉ đúng 21–37%, còn claim đúng có nối thì đúng 94–96%. Ở nhóm FOL_Quant, P2 trùng đáp án với luật nhiều hơn trùng với nhãn đúng. Đây là bằng chứng thứ ba cho H1, sau K3 và BD.
  - **Hạn chế:** model chưa từng gặp claim có lượng từ ("all", "exactly") và claim đếm, nên điểm thấp một phần do khác miền. Vì vậy chỉ nên đọc **xu hướng theo kết nối**, không đọc điểm tuyệt đối.
- **Lỗi "không phân biệt quan hệ" không hoàn toàn mới.** Bộ BD (Syed et al., CIKM 2018) được dựng chính vì *"some fact-checking approaches only check if the subject and object have a relation to each other"*. Như vậy lỗi này đã được biết ở các hệ kiểm chứng KG thế hệ trước. Cái mới của mình gồm hai điểm:
  - (a) chỉ ra chính **cách tạo FactKG** khiến model neural mắc lại lỗi này;
  - (b) đo được mức độ của lỗi bằng tập đối chứng.

## 3. Đi tiếp: tự tạo benchmark hay dùng dataset khác?

**Đề xuất: làm cả hai, mỗi hướng một vai trò.**
- Tập tự tạo (K2) là phần chính, vì nó đo đúng loại claim FactKG còn thiếu.
- Dataset do người khác dựng dùng để kiểm chứng độc lập. Nó trả lời luôn lo ngại "bộ test tự sinh có đúng không".

**3.1 Tự tạo benchmark (tiếp tục K2).**
- Đã có: 222 claim. Mã SHA-256 của tập đã được khoá trước khi chạy model.
- Còn thiếu:
  - người chấm nhãn (H3);
  - phần claim multi-hop;
  - thêm mẫu (hiện mới từ 104 fact);
  - chia đôi tập: một nửa để phát triển, một nửa khoá lại.

**3.2 Dataset khác** (mình đã đọc nguồn gốc của các bộ dưới đây):

| Ưu tiên | Dataset | Là gì | Vì sao hợp | Lưu ý |
|---|---|---|---|---|
| ✅ | **BD (BirthPlace/DeathPlace)**, Syed et al., CIKM 2018 | Triple DBpedia về nơi sinh và nơi mất. Claim sai được tạo sao cho subject và object **vẫn có quan hệ với nhau** (đổi nơi sinh thành nơi mất) | Đúng loại "sai nhưng có nối", và **do người khác dựng**, nên dùng để kiểm chứng K3 một cách độc lập | **Đã chạy (dòng 10 ở mục 1).** Nhỏ: 406 triple, 386 chấm được. Chuyển triple thành câu theo mẫu. Dữ liệu lấy từ repo FAVEL |
| ✅ | **Fact-FOLX-KG**, Hao & Wu, ACL 2026 | 43.821 claim trên **DBpedia 2015**, cùng KG với FactKG. Nhãn cân bằng, 5 nhóm (có cả so sánh và đếm), chia 7 : 1,5 : 1,5. Code ở `github.com/hydragon/FOLX` | Dataset KG thứ hai. Claim sai cũng tạo bằng cách thay entity, nhưng **không có quy tắc "ngoài 4 bước"**, nên kiểm tra được lỗi kết nối có lặp lại không. DARE (Findings EMNLP 2026) đã dùng bộ này làm dataset thứ hai, nên reviewer sẽ hỏi tới | **Đã chạy (dòng 11 ở mục 1).** Dữ liệu công khai ở `dataset/*.json`. Mới chấm dev + test, chưa train trên FOLX |
| 2 | **FactBench**, Gerber et al., 2015 | Triple DBpedia, 8 quan hệ, 6 cách tạo claim sai (thay domain, range…) | Thêm một nguồn claim sai độc lập | Nhỏ; phải đo xem cách tạo nào vẫn để lại đường nối |
| 3 | YAGO3-TC (AKBC 2020), CoDEx (EMNLP 2020) | Bài toán phân loại triple, với mẫu âm do người gán nhãn hoặc mẫu âm khó | Là tiền lệ cho nhận định "mẫu âm tạo tự động quá dễ"; dùng trong phần related work | Dùng KG khác (YAGO, Wikidata), phải ánh xạ entity |
| — | KGFV (CCKS-IJCKG 2024), FactNet-Bench (2026) | Benchmark KG fact verification mới | Có thể phù hợp | **Chưa kiểm tra** cách tạo claim sai và dữ liệu có công khai không |
| — | HoVer, FEVEROUS | Dữ liệu dạng văn bản và bảng | Chỉ hợp nếu thêm nhánh LLM | Không hợp với BERT đọc KG |

## 4. Gap và định hướng Q1 (theo bộ research-skill)

**Loại gap:** gap về *tính hợp lệ của đánh giá*, tức benchmark cho phép đi đường tắt do cách sinh dữ liệu. Bộ skill xếp loại gap này là "bền", vì nó không biến mất khi model lớn hơn. Tuy vậy, vẫn phải kiểm tra trên ít nhất một phương pháp dùng LLM.

**Câu hỏi nghiên cứu:** *Các verifier trên FactKG có kiểm tra quan hệ, hay chỉ kiểm tra các entity có nối nhau?* Ba giả thuyết đã đặt trước từ 25/11:
- **H1:** model dựa vào kết nối;
- **H2:** model kiểm tra quan hệ;
- **H3:** tập đối chứng dựng sai.

| Luận điểm của paper | Trạng thái | Còn thiếu |
|---|---|---|
| L1. FactKG để lộ nhãn qua kết nối, do cách tạo claim sai (thay bằng entity "ngoài 4 bước") | Có bằng chứng trên FactKG (luật 86,0% trên claim có ≥ 2 entity). **FOLX: lỗi không lặp lại ở mức toàn bộ (56,1%)**, nhưng lặp lại ở phần dựng giống FactKG (claim "and" của Quant_Free: 89,7%) | K4 đọc toàn văn; kiểm tra thêm (đặt ngưỡng trước) giả thuyết "thay entity ⇒ lộ nhãn qua kết nối" |
| L2. Model train trên FactKG gần như không phân biệt quan hệ | **Có bằng chứng độc lập (BD, 6 checkpoint)**; K2 còn tạm thời | Người chấm (H3) cho K2; thêm một phương pháp LLM |
| L3. Train thêm với claim sai có đường nối thì sửa được lỗi | Chưa làm | Phần 3: chạy 3 seed, đo trên FactKG gốc, tập đối chứng và BD |
| ~~P2 là SOTA~~ | Bỏ, vì không qua bước "phương án đơn giản nhất" | — |

**Đánh giá thẳng:** hiện tại **chưa đạt mức Q1**, vì:
- giả thuyết "thay entity ⇒ lộ nhãn qua kết nối" mới thấy qua phân tích thêm trên FOLX, chưa được kiểm tra với ngưỡng đặt trước;
- tập đối chứng tự dựng (K2) chưa có người chấm, và mỗi model mới chấm một checkpoint trên K2;
- chưa có phần sửa (L3);
- chưa có baseline LLM.

L2 đã có bằng chứng độc lập nhờ BD, nên đây không còn là điểm yếu lớn nhất.

Khi đủ L1–L3, thêm một dataset thứ hai (BD và/hoặc Fact-FOLX-KG) và một baseline LLM, thì nhắm tới tạp chí Q1 hoặc ACL/EMNLP Findings là hợp lý. Đây là nhận định, không phải xác suất được nhận. Danh sách nơi nộp ở mục 7 của [DINH_HUONG_VA_KHUNG_PAPER.md](DINH_HUONG_VA_KHUNG_PAPER.md); cần kiểm tra lại hạng SJR trước khi chọn.

**Rủi ro lớn nhất và cách xử lý:**
1. Người chấm đồng ý dưới 90% ⇒ sửa bộ sinh; trong lúc đó dựa vào BD.
2. Đã có người công bố lỗi kết nối ⇒ thu hẹp đóng góp sang L2 và L3.
3. Phương pháp LLM không bị đánh lừa ⇒ thu hẹp kết luận về "verifier được fine-tune", và so sánh giữa các họ phương pháp.
4. Phần sửa chỉ học thuộc kiểu thay thế ⇒ tập đối chứng phải có những quan hệ không xuất hiện lúc train.

## 5. Gợi ý việc tiếp theo (theo thứ tự)

| # | Việc | Để trả lời | Ngưỡng quyết định (đặt trước khi chạy) | Chi phí |
|---|---|---|---|---|
| 1 | Chấm 100 claim trong `K2_ANNOTATION_100.csv` | Tập K2 có dùng được không | Đồng ý ≥ 90% ⇒ dùng; thấp hơn ⇒ sửa bộ sinh | Người chấm, khoảng 45 phút |
| 2 | ~~BD: chuyển triple thành câu, chạy FEVER và P2 (3 seed)~~ | Lỗi "không phân biệt quan hệ" có lặp lại trên bộ do người khác dựng không | P2 đúng ≤ 60% trên claim sai ⇒ H1 | **Xong 2/12: P2 9,8 ± 0,5% ⇒ H1** |
| 3 | Chấm tập K2 bằng mọi checkpoint (P2 3 seed, P2 và FEVER đã sửa LR, HYBRID) | Báo trung bình ± độ lệch chuẩn thay vì một checkpoint | — | GPU khoảng 15 phút |
| 4 | ~~Fact-FOLX-KG: đo luật kết nối, rồi chạy FEVER và P2 mà không train lại~~ | Lỗi kết nối có phải chỉ riêng FactKG có không | Luật ≥ 85% ⇒ lặp lại; ≤ 65% ⇒ riêng FactKG | **Xong 6/12: 56,1% ⇒ riêng FactKG** (phần dựng giống FactKG: 89,7%) |
| 5 | K4 đầy đủ: đọc toàn văn FEVER 2026, DARE, MHGCI, ClaimPKG, PGR; kiểm tra khoảng 30 paper Semantic Scholar còn thiếu | Chắc chắn chưa ai công bố | Có bài đã nêu ⇒ thu hẹp sang L2 và L3 | 1–2 ngày |
| 6 | Một baseline LLM có code (KG-GPT hoặc PGR) trên K2 và BD | Lỗi có phải chỉ ở model nhỏ không | — | API hoặc GPU |
| 7 | Phần 3: thêm claim sai có đường nối (tạo từ tập train) vào dữ liệu train, chạy 3 seed | Có sửa được lỗi không | Tập đối chứng tăng ≥ 20 điểm, trong khi FactKG test giảm ≤ 0,5 | GPU, 3–6 giờ mỗi lượt |

Việc 1–3 làm ngay trong tuần này. Việc 4–5 chạy song song. Việc 6–7 làm sau khi có kết quả của việc 1–2.

## 6. Cần thống nhất trong buổi họp

1. Có đồng ý bỏ câu chuyện "P2 là SOTA" để chuyển sang paper *chẩn đoán, tập đánh giá, cách sửa* không?
2. Ai chấm nhãn: một người hay hai người?
3. Dataset thứ hai: dùng BD (nhanh) và Fact-FOLX-KG (lớn) như đề xuất ở mục 3 không?

## Nguồn

- FactKG, mục 3.1.1 (quy tắc "ngoài 4 bước"): [arXiv 2305.06590](https://arxiv.org/abs/2305.06590)
- BD: Syed, Röder, Ngonga Ngomo, *FactCheck: Validating RDF Triples Using Textual Evidence*, CIKM 2018, [doi:10.1145/3269206.3269308](https://doi.org/10.1145/3269206.3269308). Câu trích dẫn và mô tả dataset lấy từ HybridFC (Qudus et al., ISWC 2022), mục 5.1: [arXiv 2409.06692](https://arxiv.org/abs/2409.06692). Cách đổi nơi sinh thành nơi mất theo mô tả của cùng nhóm tác giả: [arXiv 2002.06039](https://arxiv.org/abs/2002.06039). Dữ liệu: xem dòng BD ở cuối mục Nguồn
- FactBench: Gerber et al., *DeFacto: Temporal and Multilingual Deep Fact Validation*, Journal of Web Semantics 35, 2015, [doi:10.1016/j.websem.2015.08.001](https://doi.org/10.1016/j.websem.2015.08.001)
- Fact-FOLX-KG: Hao & Wu, ACL 2026, [aclanthology.org/2026.acl-long.1230](https://aclanthology.org/2026.acl-long.1230/). Cách tạo claim sai ở mục 4.1; thống kê ở mục 4.3; cách chia dữ liệu ở mục 6
- DARE: [Findings EMNLP 2026](https://aclanthology.org/2026.findings-emnlp.1315/)
- YAGO3-TC: Pezeshkpour et al., [AKBC 2020](https://akbc.ws/2020/papers/1uufzxsxfL)
- KGFV: [CCKS-IJCKG 2024](https://link.springer.com/chapter/10.1007/978-981-96-1809-5_15). FactNet: [arXiv 2602.03417](https://arxiv.org/abs/2602.03417)
- GRACE: [arXiv 2611.27350](https://arxiv.org/abs/2611.27350). MHGCI: [COLING 2025](https://aclanthology.org/2025.coling-main.311/)
- K4: `fever2026_bridge/results_20261201_k4/` (danh sách 130 paper, cách lọc, giới hạn)
- Ba seed P2: `fever2026_bridge/results_20261201_s44/seeds_summary.txt`. Luật ghép vào mọi checkpoint: `rule_on_checkpoints.txt` (cùng thư mục)
- Ba seed FEVER và HYBRID: `fever2026_bridge/results_20261201_fever_seeds/fever_seeds_summary.txt`
- Fact-FOLX-KG: `fever2026_bridge/results_20261205_folx/folx_summary.txt` (script `folx_make_claims.py`, `folx_analyze.py`). Dữ liệu: [github.com/hydragon/FOLX](https://github.com/hydragon/FOLX), thư mục `dataset/`
- BD: `fever2026_bridge/results_20261201_bd/bd_summary.txt` (script `bd_make_claims.py`, `bd_analyze.py`). Dữ liệu gốc: [github.com/ltphen/favel](https://github.com/ltphen/favel), thư mục `Datasets/BPDP`
