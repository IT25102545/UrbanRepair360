$need = [ordered]@{
  convnext = 354917376
  dinov2   = 346345912
  siglip   = 812672320
  vit      = 346293852
  depth    = 99173660
}
$root = Join-Path $PSScriptRoot "weights"
foreach ($name in $need.Keys) {
  $path = Join-Path $root "$name\model.safetensors"
  $have = 0L
  if (Test-Path $path) { $have = (Get-Item $path).Length }
  $full = [int64]$need[$name]
  $pct = [math]::Min(100, [math]::Round(100.0 * $have / $full, 1))
  $bars = [math]::Floor($pct / 5)
  $bar = ("#" * $bars).PadRight(20, "-")
  "{0,-10} [{1}] {2,5}%  {3,6:N0} / {4,6:N0} MB" -f $name, $bar, $pct, ($have / 1MB), ($full / 1MB)
}
if (Test-Path (Join-Path $root "READY")) { "READY" } else { "still downloading" }
