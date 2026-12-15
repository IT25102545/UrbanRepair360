$ErrorActionPreference = "Stop"
$root = "d:\PROJECTS\AIML NEW\live_demo\weights"
$log = "d:\PROJECTS\AIML NEW\live_demo\download_log.txt"
$models = @(
  @{ repo = "facebook/convnextv2-base-22k-224"; dir = "convnext"; weight = 354917376 },
  @{ repo = "facebook/dinov2-base"; dir = "dinov2"; weight = 346345912 },
  @{ repo = "google/siglip-base-patch16-224"; dir = "siglip"; weight = 812672320 },
  @{ repo = "google/vit-base-patch16-224"; dir = "vit"; weight = 346293852 },
  @{ repo = "depth-anything/Depth-Anything-V2-Small-hf"; dir = "depth"; weight = 99173660 }
)
"start $(Get-Date -Format o)" | Set-Content $log
foreach ($model in $models) {
  $dest = Join-Path $root $model.dir
  New-Item -ItemType Directory -Force -Path $dest | Out-Null
  foreach ($file in @("config.json", "preprocessor_config.json", "model.safetensors")) {
    $out = Join-Path $dest $file
    $item = Get-Item $out -ErrorAction SilentlyContinue
    $need = if ($file -eq "model.safetensors") { $model.weight } else { 50 }
    if ($item -and $item.Length -eq $need) {
      "skip $out" | Add-Content $log
      continue
    }
    if ($item -and $file -eq "model.safetensors" -and $item.Length -gt $need) {
      Remove-Item $out -Force
      $item = $null
    }
    "get $($model.repo) $file" | Add-Content $log
    if ($item -and $file -eq "model.safetensors" -and $item.Length -lt $need) {
      & curl.exe -L --retry 5 --retry-all-errors -C - -o $out "https://huggingface.co/$($model.repo)/resolve/main/$file"
    } else {
      & curl.exe -L --retry 5 --retry-all-errors -o $out "https://huggingface.co/$($model.repo)/resolve/main/$file"
    }
    if ($LASTEXITCODE -ne 0) { throw "download failed $($model.repo) $file" }
    $got = (Get-Item $out).Length
    if ($file -eq "model.safetensors" -and $got -ne $need) { throw "short file $out got $got need $need" }
    "done $out $got" | Add-Content $log
  }
}
"ready $(Get-Date -Format o)" | Add-Content $log
New-Item -ItemType File -Force -Path (Join-Path $root "READY") | Out-Null
& "C:\Users\User\AppData\Local\Programs\Python\Python312\python.exe" "C:\Users\User\AppData\Local\Temp\ur360_post.py"
"posted $(Get-Date -Format o)" | Add-Content $log
