param([string]$Docx, [string]$Pdf = "")
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
  $doc = $word.Documents.Open($Docx, $false, $false)
  # compact, single-spaced contents and figure/table lists (Word built-in styles)
  foreach ($id in @(-20, -21, -22, -36)) {
    $st = $doc.Styles.Item($id)
    $st.ParagraphFormat.SpaceBefore = 0
    $st.ParagraphFormat.SpaceAfter = 3
    $st.ParagraphFormat.LineSpacingRule = 0
    $st.Font.Name = "Times New Roman"
    $st.Font.Size = 11.5
  }
  $doc.Styles.Item(-20).Font.Bold = $true
  $doc.Styles.Item(-22).Font.Bold = $false
  $doc.Styles.Item(-22).ParagraphFormat.LeftIndent = 0
  $doc.Fields.Update() | Out-Null
  foreach ($toc in $doc.TablesOfContents) { $toc.Update() | Out-Null }
  $doc.Repaginate()
  foreach ($toc in $doc.TablesOfContents) { $toc.UpdatePageNumbers() | Out-Null }
  $doc.Save()
  if ($Pdf -ne "") { $doc.ExportAsFixedFormat($Pdf, 17) }
  "pages: " + $doc.ComputeStatistics(2)
  $doc.Close($false)
} finally { $word.Quit() }
