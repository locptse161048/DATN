# run_retrain_clean.ps1 — Train lai DETECTION tren nhan sach (split_clean), 4 model x 3 seed = 12 run.
# Thu tu nhe -> nang de phat hien loi som. Uoc tinh ~5-6 gio. Chay tren host co GPU.
#
#   cd D:\DATN
#   powershell -ExecutionPolicy Bypass -File scripts\run_retrain_clean.ps1
#
# CHAY TIEP neu ngat: tu bo qua run da co best.pt.

$ErrorActionPreference = "Stop"
$py = ".\datn-env\Scripts\python.exe"

# nhe -> nang: densenet(28M) < resnet(90M) < convnext(107M) < vgg16(513M)
$models = @("densenet121", "resnet50", "convnext_tiny", "vgg16")
$seeds  = @(42, 123, 2026)

$configs = @()
foreach ($m in $models) {
    foreach ($s in $seeds) {
        $configs += "configs\detect_${m}_224_clean_s${s}.yaml"
    }
}
Write-Host "Tong run: $($configs.Count) (4 model x 3 seed)" -ForegroundColor Cyan

$t0 = Get-Date; $done = 0; $skip = 0
foreach ($cfg in $configs) {
    $run = (Select-String -Path $cfg -Pattern "^run_name:\s*(\S+)").Matches.Groups[1].Value
    $exists = Get-ChildItem "experiments\${run}_*" -Directory -ErrorAction SilentlyContinue |
              Where-Object { Test-Path (Join-Path $_.FullName "best.pt") }
    if ($exists) { Write-Host "[SKIP] $run" -ForegroundColor DarkGray; $skip++; continue }
    Write-Host "`n===== TRAIN: $run =====" -ForegroundColor Cyan
    & $py scripts\train.py --config $cfg
    if ($LASTEXITCODE -ne 0) { Write-Host "LOI o $run. Dung." -ForegroundColor Red; exit 1 }
    $done++
}
$dt = (Get-Date) - $t0
Write-Host "`nXONG. Train moi: $done | bo qua: $skip | tong $([math]::Round($dt.TotalHours,1)) gio." -ForegroundColor Green
Write-Host "Buoc tiep:" -ForegroundColor Yellow
Write-Host "  $py scripts\plot_detect_comparison.py   # bang + bieu do 3 model chinh" -ForegroundColor Yellow
