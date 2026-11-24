# Hướng dẫn dùng GPU Kaggle (T4 x2) để train P2 / FEVER

*24/11/2026. Bộ file để train nằm ở `C:\Duy Anh Le Code\kaggle_upload\factkg-p2-kit.zip` (405 MB, đặt ngoài repo để không lỡ commit).*

## 0. Chọn cách nào

| Cách | Cần gì | Khi nào dùng |
|---|---|---|
| **A. Notebook, không SSH** (khuyên dùng) | Tài khoản Kaggle | Chạy train dài: chạy nền, tắt máy cũng được |
| **B. SSH qua ngrok** | Thêm tài khoản ngrok **có xác minh thẻ** | Muốn gõ lệnh như trên GPU-03, sửa lỗi tương tác |
| **C. Kaggle CLI từ máy local** | File `kaggle.json` (API token) | Muốn đẩy và lấy kết quả từ máy mình (Claude chạy hộ được) |

**Giới hạn chung:** mỗi phiên tối đa **12 giờ**, khoảng 30 giờ GPU mỗi tuần. Với code hiện tại (FP32, 1 GPU), một lượt P2 đủ 10 epoch trên T4 ước tính mất **25–40 giờ**, nên **sẽ bị cắt giữa chừng**. Xem mục 5 trước khi chạy thật.

## 1. Chuẩn bị chung (làm một lần)

1. **Tài khoản:** vào kaggle.com → ảnh đại diện → **Settings** → **Phone verification**. Không xác minh số điện thoại thì không có GPU.
2. **Upload bộ file:** vào **Create → New Dataset**, kéo thả `factkg-p2-kit.zip`, đặt tên `factkg-p2-kit`, chọn **Private**, rồi bấm **Create**. Kaggle tự giải nén.
   - Trong zip có: `runnable/` (code P2, `train.py` đã vá để lưu checkpoint mỗi lần dev tăng, cùng `data/factkg` và `data/subgraphs` one-hop), `inj/` (input đã chèn bridge) và `bridge/` (`fever_predict.py`, `connectivity_probe.py`...).
   - FactKG có giấy phép CC BY-NC-SA, nên **để Private**.

## 2. Cách A: notebook, không SSH

1. Vào **Create → New Notebook**.
2. Ở thanh bên phải (**Session options**): chọn **Accelerator = GPU T4 x2**, bật **Internet = On**, rồi **Add Input** dataset `factkg-p2-kit`.
3. Ô 1: kiểm tra GPU và tìm đường dẫn dataset. Đường dẫn có thể là `/kaggle/input/factkg-p2-kit` hoặc có thêm một tầng thư mục; nếu khác, sửa biến `KIT` ở ô 2.
   ```python
   !nvidia-smi
   !find /kaggle/input -maxdepth 3 -name "run_stuff.py"
   ```
4. Ô 2: chép code sang thư mục ghi được rồi train P2. Lệnh giống `run_p2.sh`: batch 4, LR 5e-6, 10 epoch, seed 57.
   ```python
   KIT = "/kaggle/input/factkg-p2-kit"          # sửa nếu ô 1 cho đường dẫn khác
   !cp -r {KIT}/runnable /kaggle/working/runnable && mkdir -p /kaggle/working/runnable/models
   %cd /kaggle/working/runnable
   !FACTKG_SUBGRAPHS_TRAIN_PATH={KIT}/inj/inj_bridge5_train.pkl \
    FACTKG_SUBGRAPHS_VAL_PATH={KIT}/inj/inj_bridge5_val.pkl \
    FACTKG_SUBGRAPHS_TEST_PATH={KIT}/inj/inj_bridge5_test.pkl \
    python run_stuff.py fever_bert_bridge5_kaggle --subgraph_type one_hop --subgraph_to_use walkable \
      --batch_size 4 --learning_rate 0.000005 --n_epochs 10 2>&1 | tee train.log
   ```
   - Muốn train **FEVER baseline** thì bỏ ba dòng `FACTKG_SUBGRAPHS_...`; code sẽ tự đọc `data/subgraphs/subgraphs_one_hop_*.pkl`. Nhớ đổi tên model, ví dụ `fever_bert_baseline_kaggle`.
5. **Chạy nền:** bấm **Save Version → Save & Run All (Commit)**. Đóng trình duyệt cũng được.
6. **Lấy kết quả:** mở version vừa chạy → tab **Output**, tải về `runnable/models/*.pth`, `runnable/models/best_so_far.txt` và `runnable/train.log`.

## 3. Cách B: SSH qua ngrok

### 3.1 Chuẩn bị ngrok (làm một lần)

1. Đăng ký tại ngrok.com.
2. **Từ tháng 6/2024, ngrok bắt thêm thẻ credit hoặc debit (không nhận thẻ trả trước) mới cho dùng cổng TCP**, tức là cách SSH này. ngrok nói chỉ dùng để xác minh, không trừ tiền. Thêm thẻ ở dashboard.ngrok.com → Settings → ID verification. Không muốn thêm thẻ thì dùng cách A hoặc C.
3. Lấy **Authtoken** ở dashboard ngrok → **Your Authtoken**.
4. Trên Kaggle, trong notebook vào **Add-ons → Secrets → Add Secret**, đặt tên `ngrok_token`, dán authtoken vào, rồi tích chọn cho notebook này.

### 3.2 Ô notebook mở SSH (chỉ cho đăng nhập bằng key)

**Không dùng lại bản cũ có `root:123456` và bật đăng nhập bằng mật khẩu.** Cổng ngrok bị bot quét liên tục; lộ mật khẩu là mất máy, và có thể bị khóa tài khoản Kaggle. Bản dưới đây dùng key `duyanh-laptop` đã tạo trên laptop và đã gộp sẵn phần cấu hình GPU/conda trong `readme.md` cũ.

```python
!apt-get -qq update && apt-get -qq install -y openssh-server tmux > /dev/null
PUBKEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJr1QUm3aw4YxaNxYpI1VMtHpUXzTeLFe3dv15vjAGeb duyanh-laptop"
!mkdir -p /root/.ssh && echo "{PUBKEY}" > /root/.ssh/authorized_keys && chmod 700 /root/.ssh && chmod 600 /root/.ssh/authorized_keys
!sed -i -E 's/^#?PasswordAuthentication .*/PasswordAuthentication no/; s/^#?PermitRootLogin .*/PermitRootLogin prohibit-password/' /etc/ssh/sshd_config
!grep -q "^PasswordAuthentication no" /etc/ssh/sshd_config || echo "PasswordAuthentication no" >> /etc/ssh/sshd_config
!echo /usr/local/nvidia/lib64 > /etc/ld.so.conf.d/nvidia.conf && ldconfig
!echo 'export PATH=$$PATH:/opt/bin; source /opt/conda/etc/profile.d/conda.sh' >> /root/.bashrc
!sshd -t && service ssh restart

!pip -q install pyngrok
from pyngrok import ngrok
from kaggle_secrets import UserSecretsClient
ngrok.set_auth_token(UserSecretsClient().get_secret("ngrok_token"))
t = ngrok.connect(22, "tcp")
host, port = t.public_url.replace("tcp://", "").split(":")
print(f"ssh root@{host} -p {port}")
```

`$$PATH` có hai dấu `$` là cố ý: trong notebook, `$$` mới ra đúng một chữ `$`.

### 3.3 Kết nối và train

1. Trên laptop (PowerShell hoặc Git Bash), chạy đúng dòng `ssh root@... -p ...` mà ô trên in ra. Lần đầu máy hỏi `yes/no` thì gõ `yes`.
2. Trong SSH, chạy train trong `tmux` để rớt mạng vẫn chạy tiếp:
   ```bash
   tmux new -s train
   nvidia-smi                      # thấy 2 Tesla T4 là đúng
   # rồi chạy đúng lệnh ở ô 2 của cách A (bỏ dấu ! và %cd)
   ```
   Thoát `tmux` mà vẫn để chạy: bấm `Ctrl+B` rồi `D`. Vào lại: `tmux attach -t train`.
3. Kéo kết quả về laptop: `scp -P <port> root@<host>:/kaggle/working/runnable/models/*.pth .`

**Lưu ý:**

- **Giữ tab notebook mở:** phiên tương tác dừng thì SSH và tiến trình train cũng mất.
- **Ổ đĩa không giữ lại:** `/kaggle/working` của phiên tương tác **mất khi phiên kết thúc**. Kéo checkpoint về sau mỗi epoch.
- **Quota bị trừ suốt thời gian phiên mở,** kể cả khi không chạy gì. Xong việc thì bấm **Stop session**.
- **Mỗi phiên cho một địa chỉ ngrok mới.** Nếu SSH báo đổi host key, xóa dòng cũ bằng `ssh-keygen -R "[host]:port"`.

## 4. Cách C: Kaggle CLI từ máy local

1. Kaggle → **Settings → API → Create New Token**. Lệnh này tải về `kaggle.json`; đặt file vào `C:\Users\admin\.kaggle\kaggle.json`. **Đây là bí mật**: không gửi ai, không commit.
2. Cài: `pip install kaggle`.
3. Dùng:
   - `kaggle datasets create -p <thư mục>`: upload dữ liệu.
   - `kaggle kernels push -p <thư mục notebook>`: đẩy notebook lên và chạy nền. File cấu hình có `"enable_gpu": true`; chưa chắc chọn được riêng loại T4 x2 qua CLI.
   - `kaggle kernels status <user>/<tên>` và `kaggle kernels output <user>/<tên> -p ./ketqua`: theo dõi và tải kết quả.

Có `kaggle.json` trên laptop thì Claude chạy được các lệnh này hộ bạn, không cần SSH.

## 5a. Số đo thật trên Kaggle (24/11) và cách dùng đã chốt

| Cấu hình (BERT-base, batch 4 × 512) | Giây/bước | 10 epoch, chỉ phần train |
|---|---:|---:|
| 1 × T4, FP32 | 0,405 | 24,3 giờ |
| **1 × T4, fp16** | **0,136** | **8,2 giờ** |
| 2 × T4 (DDP), FP32 | 0,257 | 15,4 giờ |
| 2 × T4 (DDP), fp16 | 0,132 | 7,9 giờ |

- fp16 nhanh gấp 3 lần. GPU thứ hai gần như không thêm gì khi đã bật fp16, vì batch quá nhỏ.
- **Cách dùng đã chốt:** mỗi GPU chạy **một lượt train riêng** (fp16, 1 GPU), không dùng DDP.
- Code dùng cho Kaggle là `fever2026_bridge/kaggle_runnable/`, có trong `factkg-p2-kit-v2.zip`. So với code P2 cũ, bản này thêm các tùy chọn `--fp16`, `--seed`, `--sched_per_step`, `--resume` và `--stop_after_hours`. Không bật tùy chọn nào thì kết quả giống hệt code cũ (đã kiểm tra trên CPU: cùng loss từng epoch; dừng rồi chạy tiếp cũng cho cùng loss).
- Kaggle **không có sẵn `torch_geometric`** mà code import, nên phải chạy `pip install -q torch_geometric` trước.
- **Lỗi scheduler trong code upstream:** `scheduler.step()` được gọi mỗi epoch, trong khi scheduler được tạo để chạy theo từng bước với 50 bước warmup. Kết quả là LR bằng 0 suốt epoch 1 và chỉ đạt 18% của 5e-6 ở epoch 10. Tùy chọn `--sched_per_step` sửa lỗi này.

## 5. Trước khi train thật: vướng giới hạn 12 giờ

| Cấu hình | Ước tính 10 epoch | Vừa một phiên 12 giờ? |
|---|---:|---|
| 1 × T4, FP32 (code hiện tại) | 25–40 giờ | Không |
| 1 × T4, fp16 | 8–15 giờ | Sát giới hạn |
| 2 × T4, fp16 | 5–8 giờ | Vừa |

Muốn train đủ 10 epoch trên Kaggle thì code cần thêm ba thứ, sửa trên **bản sao**, mặc định vẫn giữ như cũ:

1. **fp16:** T4 không hỗ trợ bf16.
2. **Chạy 2 GPU bằng DDP,** mỗi GPU batch 2 để tổng vẫn là 4.
3. **Lưu và chạy tiếp theo epoch,** gồm cả optimizer và scheduler.

**So sánh công bằng:** khi đổi sang fp16 hoặc 2 GPU, FEVER baseline cũng phải train lại cùng cấu hình. Không đặt số FP32 từ L40S chung bảng với số fp16 từ T4.
