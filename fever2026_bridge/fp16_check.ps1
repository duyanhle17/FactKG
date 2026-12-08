# Kiem tra accuracy FP16: P2 bridge5, seed 57, sua loi scheduler, lich LR 10 epoch, dung sau epoch 1.
# So voi run FP32 tren L40S cung cau hinh (bridge5_fix_s57), epoch 1: dev 94.2937%, val loss 0.1570, train acc 88.02%.
# Chay doc lap (WMI) de dong Claude/VS Code khong lam dung. Log: FactKG_local_runs\fp16_check_s57\train.log
& (Join-Path $PSScriptRoot "bench_local_gpu.ps1") -Fp16 -SchedFix -Minutes 0 -StopAfterHours 2.5 -Name "fp16_check_s57" *>&1 |
  ForEach-Object { "$_" } | Where-Object { $_ -notmatch "^\[" } |
  Out-File -Append -Encoding utf8 "C:\Duy Anh Le Code\FactKG_local_runs\fp16_check.log"
