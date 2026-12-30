# Open a .docx in Word, refresh the table of contents and page fields, save, and export a PDF.
param([Parameter(Mandatory)][string]$Docx, [Parameter(Mandatory)][string]$Pdf)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Docx, $false, $false)
    $doc.Fields.Update() | Out-Null
    $doc.Repaginate()
    foreach ($tof in $doc.TablesOfFigures) { $tof.Update() }
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    foreach ($toc in $doc.TablesOfContents) { $toc.UpdatePageNumbers() }
    $doc.Save()
    $doc.ExportAsFixedFormat($Pdf, 17)
    "pages=" + $doc.ComputeStatistics(2) + " tocs=" + $doc.TablesOfContents.Count
    $doc.Close($false)
}
finally { $word.Quit() }
