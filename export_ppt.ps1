$ErrorActionPreference='Stop'
$ppt = New-Object -ComObject PowerPoint.Application
try {
  $ppt.Visible = $false
} catch {}
$file = (Get-ChildItem 'C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course\deliverables' -Filter '*.pptx' | Select-Object -First 1).FullName
$out = 'C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course\reports\ppt_slides'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$pres = $ppt.Presentations.Open($file, $false, $false, $false)
$pres.Export($out, 'PNG', 1600, 900)
$pres.Close()
$ppt.Quit()
Write-Output 'exported'
