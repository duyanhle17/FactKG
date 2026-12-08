# Chay lan luot 4 lan do toc do, doc lap voi Claude/VS Code. Tong hop vao FactKG_local_runs\chain.log
# Dung giua chung: dong cua so PowerShell "bench_chain" (thu nho tren taskbar), hoac: Stop-Process -Name python
$S   = Join-Path $PSScriptRoot "bench_local_gpu.ps1"
$Log = "C:\Duy Anh Le Code\FactKG_local_runs\chain.log"
New-Item -ItemType Directory -Force (Split-Path $Log) | Out-Null
$host.UI.RawUI.WindowTitle = "bench_chain"
$runs = @(
  @{ Minutes = 40 },
  @{ Minutes = 15; Fp16 = $true },
  @{ Minutes = 15; Fp16 = $true; BatchSize = 8 },
  @{ Minutes = 12; Fp16 = $true; BatchSize = 16 }
)
"===== chain start $(Get-Date -Format 'yyyy-MM-dd HH:mm')" | Out-File -Append -Encoding utf8 $Log
foreach ($r in $runs) {
  "===== $(($r.GetEnumerator() | ForEach-Object { "$($_.Key)=$($_.Value)" }) -join ' ')  ($(Get-Date -Format 'HH:mm'))" |
    Out-File -Append -Encoding utf8 $Log
  & $S @r *>&1 | ForEach-Object { "$_" } | Where-Object { $_ -notmatch "^\[" } | Out-File -Append -Encoding utf8 $Log
}
"===== chain done $(Get-Date -Format 'HH:mm')" | Out-File -Append -Encoding utf8 $Log
