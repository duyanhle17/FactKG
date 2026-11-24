# Định hướng paper Q1: FactKG đang đo "có đường nối", chưa đo "kiểm chứng"

*Ghi chú nghiên cứu 23/11/2026. Số liệu mục 1 là **đo thật trên dev** (CPU, không model, không train), script ở [`connectivity_probe.py`](../fever2026_bridge/connectivity_probe.py). Mọi thứ ở mục 4 trở đi là **kế hoạch, chưa có kết quả**. Bản khung paper ở [PAPER_SKELETON_20261123.md](PAPER_SKELETON_20261123.md).*

## 0. Tóm tắt

1. **Phát hiện mới:** một luật không dùng model, "claim đúng khi mọi cặp entity nối được trong ≤ 2 bước trên DBpedia", đạt **94,71% multi-hop dev**, cao hơn P2 (93,90%) đã train 7 giờ. Ghép luật này vào FEVER (không train lại) cho **94,99% dev**, bằng P2 (94,92%).
2. **Nguyên nhân nằm ở cách FactKG sinh dữ liệu:** claim False được tạo bằng cách thay một entity bằng entity nằm **ngoài 4 bước** trên DBpedia (FactKG, mục 3.1.1). Vì vậy "có đường nối ngắn" gần như chính là nhãn ở multi-hop và conjunction.
3. **Hệ quả cho paper bridge:** câu chuyện "bridge đạt SOTA 95,34%" rất dễ bị reviewer bác: phương án đơn giản nhất (luật 1 bit) cho cùng kết quả trên dev. Trên 188 claim multi-hop mà cấu trúc nói ngược nhãn, P2 chỉ đúng 70% và 51% (không hơn FEVER).
4. **Hướng khuyến nghị cho Q1:** đổi luận điểm chính thành *"benchmark đang đo kết nối, không đo kiểm chứng"*: chứng minh artifact, dựng **tập test đối chứng** (claim False nhưng vẫn có đường nối ngắn), đánh giá lại các nhóm phương pháp, rồi mới đề xuất cách train sửa lỗi. Bridge trở thành công cụ, không còn là đóng góp chính.
5. **Không cần GPU cho bước đầu:** kiểm tra trên test, tìm paper, dựng tập đối chứng và chạy suy luận BERT trên CPU đều làm được ngay.

## 1. Phát hiện: chỉ cần biết "có đường nối" là đoán được nhãn

### 1.1 Số liệu (dev, 13.266 claim)

Đặc trưng duy nhất: với mỗi cặp entity trong `Entity_set`, KG có cạnh thẳng hoặc đường 2 bước không (lấy từ `bridges_dev.pkl` đã có). Không dùng nhãn `types`, không dùng Evidence vàng.

*Bảng dưới là **dev**. Con số 95,34% của P2 trong báo cáo 18/11 là **test**; trên dev P2 đạt 94,92%. Luật chưa chạy trên test (xem K1).*

**HYBRID làm gì:** giữ dự đoán của FEVER, trừ những claim có ≥ 2 entity, không có từ phủ định, và chưa nối thẳng hết các cặp (8.659/13.266 claim dev). Ở những claim này, thay đáp án của FEVER bằng luật. Luật sửa được 960 câu FEVER sai (751 là multi-hop) và làm hỏng 306 câu FEVER đúng; ròng +654 câu, tức 90,06% → 94,99%.

| Hệ thống (dev) | One-hop | Multi-hop | Conjunction | Existence | Negation | Overall |
|---|---:|---:|---:|---:|---:|---:|
| FEVER tái lập | 94,46 | 77,36 | 95,95 | 96,77 | 91,29 | 90,06 |
| P2 bridge5 (train lại) | 95,68 | 93,90 | 97,34 | 97,53 | 89,10 | 94,92 |
| **RULE**: đúng ⇔ mọi cặp nối trong ≤ 2 bước | 87,12 | **94,71** | 96,97 | 51,94 | 31,04 | 81,79 |
| RULE, đảo nhãn nếu claim có từ phủ định | 86,77 | 94,37 | 96,69 | 51,72 | 68,54 | 86,94 |
| **HYBRID**: FEVER, thay bằng RULE khi claim có ≥ 1 cặp, không phủ định, không nối thẳng hết | 94,50 | 94,57 | 96,90 | 96,77 | 91,29 | **94,99** |
| Cây quyết định độ sâu 8 trên 12 đặc trưng cấu trúc (5-fold CV) | 87,12 | 95,95 | 97,78 | 58,71 | 28,85 | 82,54 |

**Tỷ lệ claim nối được trong ≤ 2 bước, theo nhãn và tag `substitution`:**

| Nhóm | True | False (có tag substitution) |
|---|---:|---:|
| Multi-hop | 92,4% (n=1.819) | **2,5%** (n=1.729) |
| Conjunction | 95,7% (n=1.916) | **1,5%** (n=2.388) |
| One-hop | 99,3% (n=1.299) | 25,4% (n=1.245) |

One-hop False còn 25% nối được vì một phần được tạo bằng **thay relation** (entity giữ nguyên nên vẫn nối nhau). Multi-hop và conjunction chỉ dùng **thay entity**, nên claim False gần như không bao giờ có đường nối ngắn.

### 1.2 Vì sao: quy tắc sinh claim của FactKG

FactKG (Kim et al., ACL 2023), mục 3.1.1: entity thay thế ẽ phải thỏa *"ẽ is outside 4-hops from all entities in C on DBpedia"*, rồi qua NLI hai chiều. Mục 3.1.2 và 3.1.4: claim False của conjunction và multi-hop đều tạo bằng cách thay entity này.

Nói cách khác, khoảng cách trên KG được dùng **để tạo nhãn**. Một hệ thống tìm được đường nối 2 bước sẽ "đọc" được nhãn mà không cần biết relation trên đường đó có khớp với claim không.

**Cần nói cho công bằng:** "không có đường nối ⇒ False" là suy luận **đúng**. Cái sai là chiều ngược lại, "có đường nối ⇒ True". FactKG gần như không có claim False nào có đường nối ngắn, nên benchmark không phân biệt được một verifier thật với một bộ kiểm tra kết nối.

### 1.3 Điều này nói gì về P1, P2

- **P1** (chèn bridge, không train): model cũ đổi sang True mỗi khi thấy đường nối, kể cả đường giả. Con số "sửa 95% lỗi multi-hop True" vì vậy **chưa chứng minh** BERT biết suy luận 2 bước. Nó tương thích với giải thích "thấy đường nối ⇒ True".
- **P2** (train lại): phần tăng nằm ở 3.367 claim multi-hop mà cấu trúc khớp nhãn (77,5% → 96,0%). Ở tập con cấu trúc ngược nhãn:

| Multi-hop dev, cấu trúc ngược nhãn | n | FEVER | P2 |
|---|---:|---:|---:|
| Nối trong ≤ 2 bước nhưng **False** | 50 | 70,0 | 70,0 |
| Không nối trong ≤ 2 bước nhưng **True** | 138 | 75,4 | **51,4** |

- **FEVER 2026** đã thấy dấu hiệu này: feature quan trọng nhất của XGBoost là *số thành phần liên thông* (importance 0,211, Bảng 9), và họ viết đây là "the single most decisive signal for fact verification in this domain". Họ **không** nối nó với quy tắc sinh claim, và feature của họ chỉ nhìn subgraph one-hop nên XGBoost chỉ đạt 66,54%. Một bit "nối trong 2 bước" cho 82% overall.

### 1.4 Thận trọng

- Đây là **dev**, và luật được nghĩ ra sau khi thấy hiện tượng ở P1. Mình đã thử 2 biến thể trên dev. Luật đã được **đóng băng** trong script; phải chạy trên test **một lần** (mục 6, K1).
- Chưa tìm thấy paper nào chỉ ra artifact này (đã tìm qua tool của bộ skill trên 9 nguồn và WebSearch). "Chưa thấy" không có nghĩa là "chưa ai làm": cần quét toàn bộ paper trích dẫn FactKG (K4).

### 1.5 K1 (24/11/2026): kiểm tra trên test, chạy một lần, luật giữ nguyên như 23/11

`bridges_test.pkl` kéo từ GPU-03 (SHA-256 khớp máy chủ). Kết quả ở `fever2026_bridge/results_20261117/connectivity_test_K1.json`.

| Test (9.041 claim) | One-hop | Multi-hop | Conjunction | Existence | Negation | Overall |
|---|---:|---:|---:|---:|---:|---:|
| FEVER tái lập | 95,51 | 80,68 | 97,13 | 97,36 | 91,63 | 92,60 |
| P2 bridge5 (train lại) | 97,34 | 93,60 | 96,58 | 97,24 | 90,79 | **95,34** |
| RULE (không model) | 91,33 | **93,97** | 96,61 | 47,59 | 31,20 | 80,72 |
| HYBRID (FEVER + RULE, không train lại) | 95,61 | 93,81 | 96,61 | 97,36 | 91,55 | **95,16** |

- **Ngưỡng đặt trước (HYBRID ≥ 94,5%) đã đạt: artifact được xác nhận trên test.**
- HYBRID và P2 không khác nhau có ý nghĩa: 249 câu chỉ HYBRID đúng, 266 câu chỉ P2 đúng, McNemar chính xác p = 0,48.
- Luật không model đạt multi-hop 93,97%, nhỉnh hơn P2 (93,60%).
- Multi-hop có cấu trúc ngược nhãn trên test: nối được nhưng False (n=34): FEVER 44,1%, P2 58,8%; không nối được nhưng True (n=79): FEVER 81,0%, P2 78,5%. Mẫu nhỏ, chỉ mang tính mô tả.

## 2. "Tìm gap" là gì

**Gap (khoảng trống nghiên cứu)** là một câu hỏi thỏa cả ba điều kiện:

1. **Quan trọng:** trả lời xong thì người khác phải đổi cách làm hoặc cách đánh giá.
2. **Chưa được trả lời:** đã tìm kỹ (nhiều nguồn, nhiều cách gọi khác nhau, đọc toàn văn bài gần nhất) mà không ai trả lời.
3. **Trả lời được:** có một thí nghiệm khả thi cho ra kết quả khác nhau tùy giả thuyết nào đúng.

**Những thứ *không* phải gap** (bộ skill gọi là "engineering vs gap"):

- "Chưa ai chạy phương pháp X trên dataset Y": gap rất yếu, reviewer Q1 gọi là "incremental".
- Baseline của mình chưa tune, bug, rò dữ liệu giữa split: đó là lỗi kỹ thuật, sửa đi, không phải phát hiện.
- Hơn SOTA 0,3 điểm trong nhiễu seed: không phải gap.

**Các loại gap thường gặp:** gap phương pháp (chưa có cách giải), gap tổng quát hóa (chạy tốt ở A, chưa biết ở B), **gap về tính hợp lệ của đánh giá** (benchmark không đo điều nó tuyên bố). Phát hiện ở mục 1 thuộc loại thứ ba. Bộ skill gọi là `evaluation_validity_gap: shortcut_exploitation`, và đây là loại có "độ bền" cao: nó không bị xóa khi có model lớn hơn.

**Bộ skill "giết" một gap bằng các cổng:** tìm với nhiều từ khóa thay thế (kill-search), chỉ trích dẫn bài đã đọc toàn văn, kiểm tra lỗi kỹ thuật, kiểm tra có phương án đơn giản hơn không (Parsimony Gate), cần ít nhất 2 nguồn độc lập ủng hộ, rồi cho 5 vai phản biện tấn công. Gap ở mục 1 đã qua cổng "phương án đơn giản" theo chiều ngược: chính nó **là** phương án đơn giản đánh bại P2.

## 3. Bản đồ paper

### 3.1 Bài gần nhất (đã đọc phần liên quan)

| Paper | Làm gì | Giới hạn liên quan tới mình |
|---|---|---|
| FactKG (Kim et al., ACL 2023) | Dataset, claim False bằng thay entity ngoài 4 bước | Chỉ kiểm tra "còn đúng hay không" (99,4% trên 1.000 mẫu), không kiểm tra **tín hiệu cấu trúc** của claim False |
| Opsahl (FEVER 2024) | BERT + subgraph single-step, 93,49% | 1 lượt chạy, không dataset thứ hai, dùng `Entity_set` vàng, tự nêu multi-hop yếu nhất |
| FEVER 2026 (Upadhyay et al.) | Phân tích: BERT 92,68%, XGBoost 66,54% | Thấy "số thành phần liên thông" quan trọng nhất nhưng không giải thích bằng quy tắc sinh dữ liệu; chỉ one-hop |
| ClaimPKG (Findings ACL 2025) | LLM nhỏ sinh pseudo-subgraph, tự nối entity | Test trên **2.000 claim lấy mẫu**, không có baseline BERT one-hop, không báo phương sai; có thử zero-shot trên HoVer/FEVEROUS |
| PGR 2025, DARE 2026, TrustFV 2026 | LLM sinh chương trình / agent / ràng buộc path | Đều đi tìm path trên KG, nên có thể cũng hưởng lợi từ artifact; chưa ai tách phần lợi này ra |
| Fact-FOLX-KG (ACL 2026) | Dataset mới, 43.821 cặp claim–công thức, thêm so sánh và đếm | Cần kiểm tra họ sinh claim False thế nào (có lặp lại quy tắc khoảng cách không) |

### 3.2 Bài bạn có thể chưa đọc (tool của skill tìm ra, nên đọc)

| Ưu tiên | Paper | Vì sao cần |
|---|---|---|
| 1 | Schuster et al. 2019, *Towards Debiasing Fact Verification Models* (EMNLP) | Mẫu chuẩn của paper "dataset có artifact + tập test đối xứng". Q1 reviewer sẽ so với bài này |
| 1 | Gardner et al. 2020, *Evaluating Models' Local Decision Boundaries via Contrast Sets* | Phương pháp dựng cặp claim gốc / claim sửa tối thiểu, đúng thứ mình cần |
| 1 | Li et al. 2023, *Evaluating GNNs for Link Prediction: Current Pitfalls and New Benchmarking* (NeurIPS) | **Hiện tượng y hệt ở link prediction:** mẫu âm ngẫu nhiên nằm xa trong graph nên heuristic đếm láng giềng chung giải được; họ dựng mẫu âm khó (HeaRT). Đây là phép tương tự liên ngành rất mạnh cho related work |
| 1 | Safavi & Koutra 2020, *CoDEx* (EMNLP) | Triple classification với mẫu âm khó thay vì mẫu âm ngẫu nhiên |
| 2 | Ciampaglia et al. 2015 (PLoS ONE); Shi & Weninger 2016 PredPath (KBS); Shiralkar et al. 2017 Knowledge Stream (ICDM) | Dòng "path giữa hai entity ⇒ độ đúng" có từ 2015. Bridge của mình phải trích dẫn dòng này, không được trình bày như ý tưởng mới |
| 2 | KG-GPT (Findings EMNLP 2023), FactGenius (FEVER 2024) | Baseline LLM trên FactKG có code |
| 2 | *Evidence Absence Is Not Evidence Insufficiency: Diagnosing NEI Construction Artifacts* (Findings 2026) | Cùng tinh thần "artifact do cách sinh dữ liệu", ở FEVER dạng văn bản |
| 2 | HoVer (Findings EMNLP 2020) | Theo kết quả tìm kiếm, claim "not supported" 4-hop cũng tạo bằng thay entity: cần kiểm tra có cùng loại artifact không |
| 3 | GraphCheck (2025), Causal Walk (AAAI 2024), CrossAug (CIKM 2021), *Counterfactual Debiasing for Fact Verification* (ACL 2023) | Các cách khử thiên lệch đã có, cần so khi đề xuất cách train sửa lỗi |
| 3 | KGQAGen-10k (2025, Wikidata, câu hỏi ≥ 2 bước) | Nguồn để dựng dataset thứ hai trên Wikidata (mục 5) |

## 4. Hai hướng đi

### 4.1 Hướng SOTA: cần gì, và mượn flow của người khác được không

**Mượn flow rồi cải tiến là cách làm bình thường và hợp lệ**, với bốn điều kiện: trích dẫn rõ flow gốc; chỉ đổi một thứ tại một thời điểm và đo phần tăng của riêng nó (ablation); cùng giao thức (split, `Entity_set`, số seed, ngân sách tune); không đặt tên mới kiểu "-Net" cho phép ghép hai thứ có sẵn.

**Nhưng trên FactKG, hướng SOTA hiện có ba vấn đề:**

1. **Artifact:** reviewer biết quy tắc 4 bước sẽ hỏi "luật kết nối đạt bao nhiêu?". Hiện câu trả lời là bằng P2 trên dev.
2. **Biên độ:** 95,34% so với 93,49% của Opsahl. Từ đây trở lên mỗi điểm phải chứng minh bằng nhiều seed, và trần dataset (nhãn nhiễu khoảng 0,6% theo chính FactKG) không còn xa.
3. **Một dataset:** Q1 thường đòi ít nhất 2 dataset. Opsahl và FEVER 2026 đều chỉ có FactKG, đó là giới hạn họ tự nêu.

**Thuật toán "phức tạp hơn" không phải lời giải.** Bộ skill có hẳn cổng Parsimony: thêm module mà không có ablation chứng minh từng module có lợi thì bị loại. Thuật toán của bạn đơn giản là **điểm cộng** nếu luận điểm đúng chỗ.

**Nếu vẫn muốn một kết quả "SOTA" hợp lệ:** hãy là SOTA trên **tập đối chứng** (mục 4.2), nơi luật kết nối thất bại. Flow phù hợp nhất cho việc đó là một verifier **đối chiếu chuỗi relation trên path với claim** (V4 cũ đọc từng cặp claim–path, có thể dùng lại) và **train với path giả cùng điểm đầu cuối nhưng sai relation**. Đây là giả thuyết, phải đo.

### 4.2 Hướng không-SOTA (khuyến nghị): từ giới hạn của họ

**Câu hỏi nghiên cứu:** *Các hệ kiểm chứng trên FactKG đang kiểm tra chuỗi relation, hay chỉ kiểm tra hai entity có nối nhau không?*

Bộ skill yêu cầu viết câu hỏi thành ba giả thuyết cạnh tranh, mỗi cái dự đoán một kết quả khác nhau:

| | Giả thuyết | Dự đoán trên claim False *có* đường nối ngắn |
|---|---|---|
| H1 (focal) | Model dựa vào kết nối | Accuracy ≤ 60%, trong khi claim False gốc ≥ 90% |
| H2 (đối thủ) | Model kiểm tra relation | Accuracy ≥ 85% |
| H3 (nhiễu) | Tập đối chứng dựng sai (claim thực ra đúng, câu vô nghĩa) | Người chấm không đồng ý nhãn trên > 10% mẫu |

**Cả hai kết quả đều ra được paper.** Nếu H1 đúng: paper đánh giá/benchmark, cộng phương pháp sửa. Nếu H2 đúng (P2 vẫn ≥ 85%): P2 được chứng minh mạnh hơn hẳn, câu chuyện SOTA trở nên đáng tin.

### 4.3 Đề xuất: một paper ba phần

| Phần | Nội dung | Cần GPU? |
|---|---|---|
| 1. Chẩn đoán | Quy tắc 4 bước ⇒ kết nối rò nhãn. Luật 1 bit, phân rã theo nhóm và tag, áp dụng lên FEVER, P2 và (nếu được) một hệ LLM | Không |
| 2. Benchmark | **Tập đối chứng** dựng từ dev (có Evidence vàng): mỗi claim True ghép với một bản sửa tối thiểu thành False nhưng **vẫn nối được trong ≤ 2 bước** | Không |
| 3. Sửa | Train với path giả cùng điểm đầu cuối (hard negative). Báo cáo cả FactKG gốc lẫn tập đối chứng, 3 seed | Có |

Cách dựng tập đối chứng (bản đầu, mỗi bước có kiểm tra):

1. Lấy claim True ở dev có Evidence vàng, ví dụ chuỗi `Apollo_12 –crewMembers→ X –dateOfRet→ "June 1981"`.
2. Thay entity B bằng B' **cùng type**, sao cho: (a) B' nối với A trong ≤ 2 bước theo **một chuỗi relation khác**; (b) chuỗi relation vàng **không** dẫn từ A tới B'. Như vậy kết nối nói "đúng", còn KG nói "sai".
3. Thay chuỗi tên entity trong câu claim (giống cách FactKG làm), bỏ claim không tìm thấy mention.
4. Lọc bằng NLI hai chiều như FactKG; 2 người chấm 200 mẫu, báo hệ số đồng thuận.
5. Chia đôi: **một nửa để phát triển, một nửa khóa lại, chỉ chạy một lần** (tránh lặp lại chuyện "xem test nhiều lần").

## 5. Chống "overfit một dataset"

Vấn đề không hẳn là overfit theo nghĩa train/test. Đúng hơn: model học **tín hiệu riêng của cách FactKG sinh dữ liệu**, nên đổi sang dataset sinh theo cách khác là tụt. Các lựa chọn, xếp theo chi phí:

| Lựa chọn | Đo được gì | Chi phí |
|---|---|---|
| Tập đối chứng FactKG (mục 4.3) | Có phụ thuộc kết nối không | Thấp, CPU |
| FactKG với entity tự nhận diện (bỏ `Entity_set` vàng) | Có sống được khi không có entity vàng không (ClaimPKG đã làm) | Trung bình |
| Fact-FOLX-KG | Dataset KG thứ hai; trước hết kiểm tra cách sinh claim False | Trung bình, tùy lấy được dữ liệu |
| Dựng claim từ KGQA đa bước (KGQAGen-10k trên Wikidata, hoặc CWQ như TrustFV) | KG khác (Wikidata/Freebase), mẫu âm do mình kiểm soát | Cao |
| Zero-shot HoVer/FEVEROUS | Chuyển sang văn bản | Không hợp với BERT-trên-KG; chỉ nên làm nếu có nhánh LLM |

Tối thiểu cho Q1: FactKG gốc + tập đối chứng + **một** dataset KG khác.

## 6. Kế hoạch thực nghiệm

### 6.1 Làm ngay, chỉ cần CPU (ưu tiên theo thứ tự)

| # | Việc | Ngưỡng quyết định (đặt trước khi chạy) |
|---|---|---|
| K1 | Chép `~/duyanh_bridge/out/bridges_test.pkl` từ GPU-03 về (đã có sẵn do `run_p2.sh` tạo), chạy `connectivity_probe.py` trên test **một lần** | HYBRID test ≥ 94,5% (gần P2 95,34%) ⇒ artifact xác nhận trên test, đi hướng 4.3. Dưới 93% ⇒ xem lại, artifact yếu hơn trên test |
| K2 | Pilot tập đối chứng: 300 claim multi-hop True của dev, dựng bản False theo mục 4.3 (cần máy có KG, ≥ 16 GB RAM: GPU-03/R3 chạy CPU được) | ≥ 200 cặp hợp lệ sau lọc; người chấm đồng ý ≥ 90% |
| K3 | Chạy `fever_predict.py` trên CPU cho FEVER và P2 với tập pilot | P2 ≤ 60% ⇒ H1. P2 ≥ 85% ⇒ H2. Ở giữa ⇒ tách theo loại relation |
| K4 | Quét mọi paper trích dẫn FactKG (cần Semantic Scholar API key, mục 8), tìm "substitution", "4-hop", "shortcut", "connectivity" | Có bài đã công bố đúng phát hiện này ⇒ thu hẹp đóng góp sang phần 2–3 |
| K5 | Che tên relation trong bridge (thay bằng `[REL]`) rồi chạy P2 trên multi-hop dev bằng CPU | Accuracy giảm < 3 điểm ⇒ P2 không đọc relation, thêm bằng chứng cho H1 |

Ước lượng: BERT-base suy luận trên CPU khoảng 0,2–0,5 giây/claim, nên 3.555 claim multi-hop mất khoảng 15–30 phút.

### 6.2 Khi có GPU

1. Train P2 với hard negative (path giả cùng điểm đầu cuối), 3 seed; FEVER gốc 3 seed.
2. Ablation trên dev: không hard negative; xáo bridge; chỉ path 2 bước; số bridge 3/5/10.
3. Một baseline LLM có code (KG-GPT hoặc ClaimPKG, hoặc TrustFV) trên tập đối chứng.
4. Encoder khác (DeBERTa-v3) để thấy kết luận không phụ thuộc BERT.

## 7. Q1: nộp ở đâu và reviewer sẽ đòi gì

**Lựa chọn nơi nộp** (phải tự kiểm tra hạng hiện hành trên scimagojr.com, hạng đổi theo năm):

- Tạp chí thường được xếp Q1 trong mảng này: *Information Processing & Management*, *Knowledge-Based Systems*, *Expert Systems with Applications*, *IEEE TKDE*, *TACL*. KBS đã đăng các bài khử thiên lệch cho fact verification và bài PredPath (2016) nằm trong related work, nên rất hợp chủ đề.
- Nếu đi hội nghị: ACL/EMNLP (main hoặc Findings) xếp hạng CORE A*/A, không theo Q.

**Q1 reviewer sẽ kiểm tra:**

1. Baseline đơn giản nhất đã có chưa (ở đây: luật kết nối, HYBRID, claim-only).
2. Ít nhất 2 dataset hoặc một tập đánh giá độc lập.
3. Nhiều seed, khoảng tin cậy, kiểm định theo cặp.
4. Test chỉ chạy một lần; ghi rõ những gì đã chọn trên dev.
5. Ablation cho từng thành phần.
6. Related work đủ dòng cũ (path-based fact checking 2015–2017) và dòng artifact (Schuster 2019, HeaRT 2023).

**Đánh giá thẳng vị trí hiện tại:** với câu chuyện "bridge đạt 95,34%" và 1 seed, 1 dataset, mức phù hợp là workshop FEVER, và có rủi ro bị bác vì artifact. Với bản ba phần ở mục 4.3 đã có đủ kết quả, mục tiêu Q1 journal hoặc Findings là hợp lý. Đây là nhận định, không phải tỉ lệ đậu.

## 8. Dùng bộ skill thế nào

**Cài đặt trên máy này:** script tìm kiếm cần `pip install defusedxml pypdf`. PyMuPDF bị Windows Application Control chặn, nên dùng `pypdf` để đọc PDF. Thư mục `research-skill/` là một repo git riêng nằm trong repo FactKG; đừng `git add` nó (nên thêm vào `.gitignore`).

**Semantic Scholar API key:** đừng dán key vào chat. Lưu vào một file ngoài repo, ví dụ `C:\Users\admin\.s2_key`, rồi báo mình; mình sẽ nạp bằng `export S2_API_KEY=$(cat ~/.s2_key)` cho từng lệnh. Không có key thì tool vẫn chạy với OpenAlex, arXiv, ACL, Crossref nhưng Semantic Scholar bị giới hạn tốc độ.

**Quy trình review paper với bộ skill** (chạy từ `research-skill/research-scientist/`):

| Bước | Lệnh | Ra gì |
|---|---|---|
| Tìm rộng | `scripts/search_papers.py "<chủ đề>" --known-source-id arxiv=2305.06590 --out x.json --compact` | Danh sách đã khử trùng, có kiểm tra "bài đã biết có xuất hiện không" |
| Tìm bài chưa thấy | `scripts/citation_trails.py <OpenAlex ID của FactKG>` rồi `scripts/citation_graph.py --seeds ...` | Mọi bài trích dẫn FactKG và các cụm đồng trích dẫn |
| Đọc toàn văn | `scripts/resolve_fulltext.py`, `scripts/extract_pdf_blocks.py`, `scripts/local_evidence.py --question "how are refuted claims generated"` | Trả lời có trích nguồn, hoặc `ABSTAIN` nếu không đủ chứng cứ |
| Kiểm gap | `scripts/gap_pipeline.py --target-venue-tier q1_or_tier_a --subfield-preset nlp_llm --strict-triage` | Gap sống sót hoặc mã loại (`DROP_ALREADY_SOLVED`, `DROP_OVERCOMPLICATED`, ...) |
| Chấm so với bài gần nhất | `scripts/compare_scorecards.py --strict-related-panel --min-related 3` | Điểm /10 có neo vào ≥ 3 bài gần nhất |

**Khử "AI slop" khi viết:** `scripts/humanizer_lint.py draft.md --strict` bắt 26 dấu hiệu văn AI và lời khen sáo rỗng; `scripts/check_manuscript_ledger.py` buộc mọi con số trong bài trỏ về file kết quả. Nguyên tắc chính: không đặt tên kêu cho phép ghép hai thứ có sẵn, không dùng tính từ không có số đi kèm ("significant", "novel"), mỗi đoạn một ý.

## 8b. Lỗi scheduler trong code upstream (phát hiện 24/11/2026)

`train.py` gọi `scheduler.step()` **mỗi epoch một lần**, trong khi `run_stuff.py` tạo `get_linear_schedule_with_warmup(warmup=50, total=len(loader)*n_epochs)` theo **từng bước**. Đã kiểm chứng bằng số:

- LR suốt epoch 1 **bằng 0**; dev sau epoch 1 = 51,56% (log P2), tức ngang đoán ngẫu nhiên.
- Từ epoch 2 tới epoch 10, LR chỉ đi từ 2% lên **18%** của 5e-6. Dev vẫn tăng ở epoch 10.
- Code gốc `fever2026_official/upstream/train.py:161` cũng vậy.

**Hệ quả:**

- FEVER 92,60% và P2 95,34% đều là model **chưa train đủ**. Có thể cả số 92,68% của FEVER 2026 cũng thế. Opsahl đạt 93,49% với LR 5e-5, gấp 10 lần, nên phần nào bù được lỗi này.
- Đây là lỗi kỹ thuật, **không phải gap**. Nhưng paper phải nói rõ, và mọi so sánh chính phải train lại cả baseline lẫn P2 với scheduler đúng (`--sched_per_step` trong `kaggle_runnable`).
- Với LR đúng, có thể chỉ cần ít epoch hơn, tức rẻ hơn. Cần đo.

## 9. Nên dừng hoặc sửa

- **Tên "Missing Bridges, Not Missing Reasoning"** và câu "BERT biết suy luận 2 bước" trong báo cáo 18/11: dữ liệu hiện tại không ủng hộ. Giữ lại sau khi có K3.
- **So "95,34% > 93,49%" như đóng góp chính:** chỉ báo cáo kèm luật kết nối và HYBRID.
- **Tinh chỉnh bridge theo test,** kể cả "không chèn cho negation": chọn trên dev, chạy test một lần.
- **Thêm module cho có vẻ phức tạp:** mỗi module phải có ablation.

## Nguồn

- FactKG: [arXiv 2305.06590](https://arxiv.org/abs/2305.06590), mục 3.1.1–3.1.4 (quy tắc ngoài 4 bước)
- Opsahl 2024: [arXiv 2408.07453](https://arxiv.org/abs/2408.07453)
- FEVER 2026, Upadhyay et al.: [ACL Anthology](https://aclanthology.org/2026.fever-1.3/), Bảng 9 và mục 12
- ClaimPKG: [Findings ACL 2025](https://aclanthology.org/2025.findings-acl.274/)
- PGR: [Findings EMNLP 2025](https://aclanthology.org/2025.findings-emnlp.293/)
- Fact-FOLX-KG: [ACL 2026](https://aclanthology.org/2026.acl-long.1230/)
- GraphCheck: [arXiv 2502.20785](https://arxiv.org/abs/2502.20785)
- Causal Walk: [AAAI 2024](https://ojs.aaai.org/index.php/AAAI/article/view/29925)
- KG-RAG dataset pitfalls / KGQAGen-10k: [arXiv 2505.23495](https://arxiv.org/abs/2505.23495)
- Kết quả tìm kiếm thô của tool skill: thư mục scratchpad của phiên 23/11 (tạm thời; chạy lại bằng lệnh ở mục 8)
