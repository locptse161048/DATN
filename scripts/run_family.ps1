# run_family.ps1 - Train PHAN LOAI HO (16 lop): DenseNet121 -> ResNet50 -> VGG16, moi model 3 seed.
# TRUOC KHI CHAY: phai co channel_stats_family.json.
#   cd D:\DATN
#   powershell -ExecutionPolicy Bypass -File scripts\run_family.ps1
$ErrorActionPreference = "Stop"
$py = ".\datn-env\Scripts\python.exe"
if (-not (Test-Path "data\interim\channel_stats_family.json")) {
    Write-Host "THIEU channel_stats_family.json - chay compute_channel_stats.py truoc." -ForegroundColor Red
    exit 1
}
$models = @("densenet121","resnet50","vgg16")   # thu tu: nhe -> nang
$t0 = Get-Date; $done = 0; $skip = 0
foreach ($m in $models) {
    foreach ($s in 42,123,2026) {
        $cfg = "configs\family_${m}_224_s$s.yaml"; $run = "family_${m}_224_s$s"
        $exist = Get-ChildItem "experiments\${run}_*" -Directory -ErrorAction SilentlyContinue |
                 Where-Object { Test-Path (Join-Path $_.FullName "best.pt") }
        if ($exist) { Write-Host "[SKIP] $run" -ForegroundColor DarkGray; $skip++; continue }
        Write-Host "`n===== TRAIN: $run =====" -ForegroundColor Cyan
        & $py scripts\train_family.py --config $cfg
        if ($LASTEXITCODE -ne 0) { Write-Host "LOI o $run. Dung." -ForegroundColor Red; exit 1 }
        $done++
    }
}
$dt = (Get-Date) - $t0
Write-Host "`nXONG. Train moi: $done | bo qua: $skip | $([math]::Round($dt.TotalHours,1)) gio." -ForegroundColor Green
Write-Host "Ket qua: experiments\family_*\figures\ (family_metrics.json, per_class.csv, confusion_family.png)" -ForegroundColor Yellow
