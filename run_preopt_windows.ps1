$jobs = @(
  "b12_ico_singlet_preopt",
  "b12_ico_triplet_preopt",
  "b12_ring_singlet_preopt",
  "b12_ring_triplet_preopt"
)


$jobDir = Join-Path $PSScriptRoot "jobs\\root_orca"
Push-Location $jobDir
try {
  foreach ($j in $jobs) {
    & orca "$j.inp" > "$j.out"
  }

  Write-Host "`n=== Energies ==="
  foreach ($j in $jobs) {
    $line = Select-String -Path "$j.out" -Pattern "FINAL SINGLE POINT ENERGY" | Select-Object -Last 1
    if ($line) { Write-Host "$j : $($line.Line)" }
  }
}
finally {
  Pop-Location
}
