<#
Do toc do train tren GPU cua may nay: chay N phut roi tu dung, in so giay/buoc va thoi gian uoc tinh cho 1 epoch.
Cau hinh giong paper FEVER va cac run cu tren L40S: BERT-base, batch 4, LR 5e-6, max 512, AdamW, seed 57, FP32.
Code: fever2026_bridge/kaggle_runnable (mac dinh giong het code tac gia; -SchedFix bat sua loi scheduler, -Fp16 bat FP16).

Vi du:
  .\bench_local_gpu.ps1                       # P2, FP32 (giong L40S), 15 phut
  .\bench_local_gpu.ps1 -Fp16                 # P2, FP16
  .\bench_local_gpu.ps1 -Variant onehop       # FEVER baseline
  .\bench_local_gpu.ps1 -Minutes 0            # chay khong gioi han (Ctrl+C de dung)

Thu muc chay nam ngoai repo: $RunRoot\bench_<variant>_<fp32|fp16>\ (log: train.log).
#>
param(
  [double]$Minutes = 15,
  [switch]$Fp16,
  [switch]$SchedFix,             # mac dinh tat = giong code tac gia va cac run cu tren L40S (scheduler step 1 lan/epoch)
  [int]$BatchSize = 4,           # paper = 4; so khac chi de do toc do (LR giu 5e-6)
  [double]$StopAfterHours = 0,   # >0: dung sach sau epoch cuoi con kip trong gioi han (vd 2.5 -> chi 1 epoch)
  [string]$Name = "",            # ten thu muc chay; mac dinh tu dat theo cau hinh
  [ValidateSet("bridge5", "onehop")][string]$Variant = "bridge5",
  [string]$RunRoot = "C:\Duy Anh Le Code\FactKG_local_runs"
)
$ErrorActionPreference = "Stop"

$Repo     = Split-Path -Parent $PSScriptRoot
$Code     = Join-Path $PSScriptRoot "kaggle_runnable"
$Runnable = Join-Path $Repo "fever2026_official\runnable"
$Py       = Join-Path $Runnable ".venv\Scripts\python.exe"
$Inj      = Join-Path $PSScriptRoot "from_gpu03_20261124\out"

# 1. Kiem tra PyTorch + GPU (Smart App Control chan torch\lib\c10.dll)
$ErrorActionPreference = "Continue"   # PS 5.1: stderr cua python khong duoc lam dung script
$check = & $Py -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '-')" 2>&1
$ok = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = "Stop"
if (-not $ok) {
  Write-Host "Khong import duoc torch:" -ForegroundColor Red
  Write-Host ($check | Out-String)
  Write-Host "Neu loi la 'Application Control policy has blocked this file' thi Smart App Control van dang bat."
  exit 1
}
Write-Host "torch: $check"

# 2. Thu muc chay (data va cache tro toi ban co san, khong copy)
$tag  = if ($Fp16) { "fp16" } else { "fp32" }
$name = "bench_${Variant}_$tag" + $(if ($BatchSize -ne 4) { "_bs$BatchSize" } else { "" })
if ($Name) { $name = $Name }
$Run  = Join-Path $RunRoot $name
foreach ($d in "data", "models", "results") { New-Item -ItemType Directory -Force (Join-Path $Run $d) | Out-Null }
$links = @{
  "data\factkg"    = Join-Path $Runnable "data\factkg"
  "data\subgraphs" = Join-Path $Runnable "data\subgraphs"
  "cache"          = Join-Path $Runnable "cache"
}
foreach ($k in $links.Keys) {
  $p = Join-Path $Run $k
  if (-not (Test-Path $p)) { New-Item -ItemType Junction -Path $p -Target $links[$k] | Out-Null }
}

# 3. P2 dung file dau vao da chen duong cau noi (bridge5); FEVER dung subgraph mot buoc mac dinh
foreach ($s in "TRAIN", "VAL", "TEST") { Remove-Item "Env:FACTKG_SUBGRAPHS_${s}_PATH" -ErrorAction SilentlyContinue }
if ($Variant -eq "bridge5") {
  $env:FACTKG_SUBGRAPHS_TRAIN_PATH = Join-Path $Inj "inj_bridge5_train.pkl"
  $env:FACTKG_SUBGRAPHS_VAL_PATH   = Join-Path $Inj "inj_bridge5_val.pkl"
  $env:FACTKG_SUBGRAPHS_TEST_PATH  = Join-Path $Inj "inj_bridge5_test.pkl"
}

$argList = "`"$Code\run_stuff.py`" $name --subgraph_type one_hop --subgraph_to_use walkable " +
           "--batch_size $BatchSize --learning_rate 0.000005 --n_epochs 10 --seed 57 --log_every 100"
if ($SchedFix) { $argList += " --sched_per_step" }
if ($Fp16) { $argList += " --fp16" }
if ($StopAfterHours -gt 0) { $argList += " --stop_after_hours $StopAfterHours" }

$log = Join-Path $Run "train.log"
$out = Join-Path $Run "stdout.log"
Write-Host "Chay: $name  (log: $log)"
$proc = Start-Process -FilePath $Py -ArgumentList $argList -WorkingDirectory $Run -NoNewWindow -PassThru `
                      -RedirectStandardError $log -RedirectStandardOutput $out

# 4. Theo doi: VRAM lon nhat va dong [progress] moi nhat
$t0 = Get-Date; $maxVram = 0
while (-not $proc.HasExited) {
  Start-Sleep -Seconds 30
  $used = [int](nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | Select-Object -First 1)
  if ($used -gt $maxVram) { $maxVram = $used }
  $last = Select-String -Path $log -Pattern "\[progress\]" -ErrorAction SilentlyContinue | Select-Object -Last 1
  $mins = ((Get-Date) - $t0).TotalMinutes
  Write-Host ("[{0:N1} phut] VRAM {1} MiB | {2}" -f $mins, $used, $(if ($last) { $last.Line.Split("]")[-1].Trim() } else { "dang nap du lieu..." }))
  if ($Minutes -gt 0 -and $mins -ge $Minutes) {
    taskkill /PID $proc.Id /T /F | Out-Null
    Write-Host "Da dung sau $Minutes phut."
    break
  }
}

# 5. Tom tat: bo qua cac buoc dau (khoi dong), lay toc do giua dong progress dau va cuoi
$rows = Select-String -Path $log -Pattern "\[progress\] train step (\d+)/(\d+).*\| ([\d.]+) min" |
        ForEach-Object { [PSCustomObject]@{ Step = [int]$_.Matches[0].Groups[1].Value; Total = [int]$_.Matches[0].Groups[2].Value; Min = [double]$_.Matches[0].Groups[3].Value } }
if (@($rows).Count -ge 2) {
  $a = $rows[0]; $b = $rows[-1]
  $sps = ($b.Min - $a.Min) * 60 / ($b.Step - $a.Step)
  $epochMin = $sps * $b.Total / 60
  Write-Host ""
  Write-Host ("== {0}: {1:N3} s/buoc, {2} buoc/epoch -> train 1 epoch ~{3:N0} phut (~{4:N1} gio), chua tinh eval dev" -f $name, $sps, $b.Total, $epochMin, ($epochMin / 60))
  Write-Host ("== VRAM lon nhat: {0} MiB" -f $maxVram)
} else {
  Write-Host "Chua du dong [progress] de tinh toc do. Xem log: $log"
}
