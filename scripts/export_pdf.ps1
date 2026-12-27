# Cap nhat muc luc, xuat PDF va kiem tra bang bi cat qua 2 trang (can Microsoft Word).
# Dung: powershell -ExecutionPolicy Bypass -File scripts/export_pdf.ps1 [duong dan .docx]
param([string]$Docx = (Join-Path $PSScriptRoot '..\reports\BAO_CAO_HOC_MAY_NHOM_12.docx'))
$Docx = (Resolve-Path $Docx).Path
$word = New-Object -ComObject Word.Application
$word.Visible = $false; $word.DisplayAlerts = 0
$bad = 0
try {
    $doc = $word.Documents.Open($Docx)
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    $doc.Repaginate()
    foreach ($toc in $doc.TablesOfContents) { $toc.UpdatePageNumbers() }
    $i = 0
    foreach ($t in $doc.Tables) {
        $i++
        $cells = $t.Range.Cells
        $first = $cells.Item(1).Range.Information(3); $last = $cells.Item($cells.Count).Range.Information(3)
        $caption = $t.Range.Paragraphs.Item(1).Previous()
        $cap = if ($caption) { $caption.Range.Information(3) } else { $first }
        if ($first -ne $last -or $cap -ne $first) { $bad++; "BANG $i BI CAT: tieu de trang $cap, bang trang $first-$last" }
    }
    "So trang: $($doc.ComputeStatistics(2)) | so bang: $i | bang bi cat: $bad"
    $doc.Save()
    $doc.ExportAsFixedFormat([IO.Path]::ChangeExtension($Docx, '.pdf'), 17)
    $doc.Close($false)
} finally { $word.Quit() }
exit $bad
