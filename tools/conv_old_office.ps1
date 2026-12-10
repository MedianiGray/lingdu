$dir = 'I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub\data\wps\files'
$all = Get-ChildItem -LiteralPath $dir -File
Write-Output ("total=" + @($all).Count)
$files = @()
foreach ($f in $all) {
  if ($f.Extension -eq '.doc' -or $f.Extension -eq '.ppt' -or $f.Extension -eq '.xls') { $files += $f }
}
Write-Output ("old=" + @($files).Count)
if (@($files).Count -eq 0) { Write-Output 'no-old-format'; exit }

foreach ($f in $files) {
  $base = [IO.Path]::GetFileNameWithoutExtension($f.FullName)
  $out = Join-Path $dir ($base + '.docx')
  if ($f.Extension -eq '.doc') {
    $out = Join-Path $dir ($base + '.docx')
    try {
      $word = New-Object -ComObject Word.Application
      $word.Visible = $false
      $word.DisplayAlerts = 0
      $doc = $word.Documents.Open($f.FullName, $false, $true)
      $doc.SaveAs2($out, 16)
      $doc.Close(0)
      $word.Quit()
      Remove-Item -LiteralPath $f.FullName -Force
      Write-Output ("OK " + $f.Name)
    } catch { Write-Output ("FAIL " + $f.Name + " " + $_.Exception.Message) }
  }
  elseif ($f.Extension -eq '.ppt') {
    $out = Join-Path $dir ($base + '.pptx')
    try {
      $ppt = New-Object -ComObject PowerPoint.Application
      $p = $ppt.Presentations.Open($f.FullName, $true, $false, $false)
      $p.SaveAs($out, 24)
      $p.Close()
      $ppt.Quit()
      Remove-Item -LiteralPath $f.FullName -Force
      Write-Output ("OK " + $f.Name)
    } catch { Write-Output ("FAIL " + $f.Name + " " + $_.Exception.Message) }
  }
}
Write-Output 'done'