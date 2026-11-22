param($src, $pdf)
$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0
try {
  $doc = $w.Documents.Open($src)
  $doc.Fields.Update() | Out-Null
  foreach ($t in $doc.TablesOfContents) { $t.Update() | Out-Null }
  $doc.Repaginate()
  foreach ($t in $doc.TablesOfContents) { $t.Update() | Out-Null }
  "tablas de figuras: " + $doc.TablesOfFigures.Count
  foreach ($t in $doc.TablesOfFigures) { $t.Update() | Out-Null }
  "resultado Fields.Update: " + $doc.Fields.Update()
  foreach ($t in $doc.TablesOfContents) { $t.Update() | Out-Null }
  $doc.Save()
  if ($pdf) { $doc.ExportAsFixedFormat($pdf, 17) }
  "paginas: " + $doc.ComputeStatistics(2)
  $doc.Close()
} finally { $w.Quit() }
