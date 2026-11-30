# Hướng dẫn chạy thêm seed cho P2 trên Kaggle (chỉ đổi seed)

*24/11/2026. P2 bridge5 giữ y như lượt đã chạy trên GPU-03 ngày 16/11. Chỉ khác số seed.*

## 0. Chạy gì, khác gì so với lần trước

| | Lần trước (GPU-03, 16/11) | Lần này (Kaggle) |
|---|---|---|
| Mô hình, dữ liệu | P2 bridge5: BERT-base, input `inj_bridge5_*` | **Giống** |
| Learning rate, batch, số epoch, scheduler, chọn checkpoint theo dev | LR 5e-6, batch 4, 10 epoch | **Giống** |
| Độ chính xác số học | FP32 | **FP32, giống** |
| Seed | 57 | **43** (GPU 0) và **44** (GPU 1), chạy song song |
| Phần thêm vào code | — | Chỉ lưu trạng thái để chạy tiếp qua phiên khác, và in tiến độ. **Không đổi cách train.** Đã kiểm tra: loss từng epoch giống hệt code cũ |

**Thời gian:** T4 chạy FP32 mất khoảng **25 giờ** cho 10 epoch, đã đo thật: 0,405 giây/bước. Mỗi phiên Kaggle tối đa 12 giờ, nên chia thành **3 phiên** (khoảng 11 giờ + 11 giờ + 4 giờ). Code tự dừng an toàn trước 11 giờ, phiên sau tự chạy tiếp.

## 1. Upload dữ liệu (làm một lần)

1. Mở thư mục `C:\Duy Anh Le Code\kaggle_upload`. Chỉ dùng file **`factkg-p2-kit-v3.zip`** (405 MB); thư mục `khong_can_upload` bỏ qua.
2. Trên kaggle.com: **Create → New Dataset** → kéo thả file zip vào.
3. Đặt tên `factkg-p2-kit-v3`, chọn **Private**, bấm **Create**. Chờ vài phút cho Kaggle xử lý xong.

Trong zip có: code P2 (`runnable/`), dữ liệu FactKG (`runnable/data/factkg/`) và input đã chèn bridge (`inj/inj_bridge5_{train,val,test}.pkl`, lấy từ GPU-03, đã đối chiếu SHA-256).

## 2. Tạo notebook (làm một lần)

1. **Create → New Notebook**, đặt tên `p2-seeds`.
2. Thanh bên phải, mục **Session options**:
   - **Accelerator:** GPU T4 x2
   - **Internet:** On
3. **Add Input** → **Your Datasets** → chọn `factkg-p2-kit-v3`.

## 3. Dán ô lệnh này (một ô duy nhất)

```python
import glob, os, subprocess, time
SEEDS = {0: 43, 1: 44}     # GPU 0 chạy seed 43, GPU 1 chạy seed 44
STOP_H = 11                # nhỏ hơn số giờ quota còn lại khoảng 1 giờ

# Tìm dữ liệu (Kaggle Python 3.13: glob ** không còn thấy dataset, nên dùng os.walk)
print("/kaggle/input:", os.listdir("/kaggle/input"))
hits = sorted(r for r, _, f in os.walk("/kaggle/input", followlinks=True) if r.endswith("/runnable") and "run_stuff.py" in f)
if not hits:   # dataset còn là file zip: giải nén ra /tmp (không tính vào Output)
    zips = [os.path.join(r, x) for r, _, f in os.walk("/kaggle/input", followlinks=True) for x in f if x.endswith(".zip")]
    if zips:
        print("giải nén", zips[0], flush=True)
        subprocess.run(f"mkdir -p /tmp/kit && unzip -q -o '{zips[0]}' -d /tmp/kit", shell=True, check=True)
        hits = sorted(r for r, _, f in os.walk("/tmp/kit") if r.endswith("/runnable") and "run_stuff.py" in f)
if not hits:
    for r, d, f in os.walk("/kaggle/input", followlinks=True):
        if r.count("/") <= 6: print(r, "|", d[:5], "|", f[:5])
    raise SystemExit("Không thấy runnable/run_stuff.py. Gửi Claude phần in ra ở trên.")
KIT = os.path.dirname(hits[0]); print("KIT =", KIT, flush=True)
assert os.path.exists(f"{KIT}/inj/inj_bridge5_train.pkl"), "thiếu thư mục inj/ trong dataset"

def find_prev(name):  # trạng thái đã lưu của phiên trước (Input = output version trước)
    return sorted(os.path.join(r, "bert-base-uncased_resume.pt") for r, _, f in os.walk("/kaggle/input", followlinks=True)
                  if r.endswith(f"/{name}/models") and "bert-base-uncased_resume.pt" in f)

!pip install -q torch_geometric
!python -c "from transformers import AutoTokenizer; AutoTokenizer.from_pretrained('bert-base-uncased')"
INJ = (f"FACTKG_SUBGRAPHS_TRAIN_PATH={KIT}/inj/inj_bridge5_train.pkl FACTKG_SUBGRAPHS_VAL_PATH={KIT}/inj/inj_bridge5_val.pkl "
       f"FACTKG_SUBGRAPHS_TEST_PATH={KIT}/inj/inj_bridge5_test.pkl")
procs = {}
for gpu, seed in SEEDS.items():
    name = f"p2_bridge5_s{seed}"
    d = f"/kaggle/working/{name}"
    os.makedirs(f"{d}/models", exist_ok=True); os.makedirs(f"{d}/results", exist_ok=True)
    subprocess.run(f"cp {KIT}/runnable/*.py {d}/ && ln -sfn {KIT}/runnable/data {d}/data", shell=True, check=True)
    prev = find_prev(name)
    if prev and not os.path.exists(f"{d}/models/bert-base-uncased_resume.pt"):
        subprocess.run(f"cp {prev[0]} {d}/models/", shell=True, check=True)
        print(name, ": chạy tiếp từ", prev[0], flush=True)
    cmd = (f"CUDA_VISIBLE_DEVICES={gpu} {INJ} python run_stuff.py fever_bert_bridge5_s{seed} "
           f"--subgraph_type one_hop --subgraph_to_use walkable --batch_size 4 --learning_rate 0.000005 "
           f"--n_epochs 10 --seed {seed} --resume --stop_after_hours {STOP_H} --log_every 500")
    procs[name] = subprocess.Popen(cmd, shell=True, cwd=d, stdout=open(f"{d}/train.log", "a"), stderr=subprocess.STDOUT)
    print("started", name, "on GPU", gpu, flush=True)
while any(p.poll() is None for p in procs.values()):
    time.sleep(600)
    print(time.strftime("%H:%M"), "-" * 50, flush=True)
    for name in procs:
        os.system(f"echo '[{name}]'; grep -E 'progress|saved best|resume\\]|Traceback' /kaggle/working/{name}/train.log | tail -2")
    os.system("nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader")
for name, p in procs.items():
    print(name, "exit code", p.returncode, flush=True)
    os.system(f"grep -E 'Test accuracy|saved best|paused|Traceback|Error' /kaggle/working/{name}/train.log | tail -4")
```

## 4. Kiểm tra nhanh trước khi chạy dài (10 phút)

1. Bấm chạy ô (Shift+Enter) ngay trong notebook.
2. Sau khoảng **10 phút**, bấm nút **Stop** (hình vuông) để dừng ô. Chạy thêm một ô nhỏ:
   ```python
   !tail -3 /kaggle/working/p2_bridge5_s43/train.log /kaggle/working/p2_bridge5_s44/train.log
   ```
   - **Đúng:** cả hai file có dòng `[progress] train step 500/21592 ...` hoặc `1000/21592 ...`.
   - **Sai:** có `Traceback`. Gửi Claude phần đó.
3. Bấm **Stop session** (góc trên bên phải) để tắt hẳn phiên thử. Nếu không tắt, hai tiến trình train vẫn chạy ngầm và tốn quota.
4. **Kiểm tra quota:** xem quota GPU tuần đã bị trừ bao nhiêu sau khoảng 10 phút này. Nếu bị trừ khoảng 20 phút (gấp đôi), báo Claude, vì 3 phiên sẽ không đủ quota trong một tuần.

## 5. Chạy thật, phiên 1

1. Bấm **Save Version** (góc trên bên phải) → chọn **Save & Run All (Commit)** → **Save**.
2. Tắt trình duyệt hoặc tắt máy đều được. Phiên này chạy khoảng **11 giờ**, rồi tự dừng có kiểm soát (log ghi `paused`).
3. Xem tiến độ: notebook `p2-seeds` → **Versions** → version đang chạy → phần log. Cứ 10 phút ô lệnh in trạng thái của **cả hai seed** và mức dùng của 2 GPU.

## 6. Phiên 2 và 3: chạy tiếp

Khi phiên trước chạy xong (version báo **Complete**):

1. Mở lại notebook `p2-seeds` (bấm **Edit**).
2. **Add Input** → chọn tab **Notebook Output** (hoặc **Your Work**) → chọn **chính notebook `p2-seeds`**, version vừa chạy xong.
3. **Không sửa gì trong ô lệnh.** Bấm **Save Version → Save & Run All**.
4. Ô lệnh tự tìm trạng thái đã lưu và in `p2_bridge5_s43 : chạy tiếp từ ...`, rồi train tiếp từ epoch đã dừng.

Ở **phiên 3** (khoảng 4 giờ), khi đủ 10 epoch, log in ra `Test accuracy: ...`. Mỗi lần chạy tiếp, Input chỉ giữ **version mới nhất**; nếu còn version cũ trong Input thì gỡ ra.

## 7. Khi xong cả 3 phiên

1. Mở version cuối → tab **Output** → tải về hai thư mục `p2_bridge5_s43/` và `p2_bridge5_s44/`. Quan trọng nhất là `train.log`, `models/bert-base-uncased.pth` và `models/best_so_far.txt`.
2. Gửi Claude phần in ra cuối cùng (các dòng `exit code`, `Test accuracy`, `saved best`) hoặc hai file `train.log`.
3. Claude sẽ đặt hai seed mới cạnh seed 57 (95,34%) để tính trung bình ± độ lệch.

## 8. Lỗi hay gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Không có lựa chọn GPU | Chưa xác minh số điện thoại, hoặc hết quota tuần |
| `IndexError: list index out of range` ở dòng `KIT = ...` | Chưa Add Input dataset `factkg-p2-kit-v3` |
| `No module named torch_geometric` | Chưa bật Internet |
| Phiên 2 không in `chạy tiếp từ` mà train lại từ đầu | Chưa Add Input output của version trước. Dừng lại, làm lại bước 6.2 |
| `exit code` khác 0 | Gửi Claude 30 dòng cuối của `train.log` |
