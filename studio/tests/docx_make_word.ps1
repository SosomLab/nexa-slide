# Word(COM)로 가져오기 시험용 문서를 만든다(페이지 편집기 PG-100 가져오기 - Word 가 실제로 만든 XML 을 import_docx 가 옮기는지).
#   pwsh -NoProfile -File studio/tests/docx_make_word.ps1 -Out <파일.docx>
# 들어가는 것: 제목 1·제목 2 문단 · 굵게·빨강·형광펜 · 글머리·번호 목록 2단계 · 3×3 표(가로 병합 1·세로 병합 1) · 그림 1(글자처럼) · 쪽 나누기
#             · 머리말 글 + 쪽 번호 필드 · 각주 1 · 글 상자 1(떠 있는 개체).
# 사용자가 Word 를 띄워 두었으면 건드리지 않고 99(판정 불가), Word 가 없으면 99. 우리가 띄운 Word 만 끝낸다. 매크로는 끈다.
# 이 파일은 BOM 이 있어야 pwsh 가 한글 주석을 바르게 읽는다.
param([Parameter(Mandatory = $true)][string]$Out)
$ErrorActionPreference = "Stop"
$path = [System.IO.Path]::GetFullPath($Out)
if (Get-Process WINWORD -ErrorAction SilentlyContinue) { Write-Output "SKIP 사용자 Word 가 실행 중"; exit 99 }
try { $w = New-Object -ComObject Word.Application } catch { Write-Output "SKIP Word 없음"; exit 99 }
try {
  $w.Visible = $false; $w.DisplayAlerts = 0; $w.AutomationSecurity = 3
  $d = $w.Documents.Add()
  $s = $w.Selection
  $s.Style = $d.Styles.Item(-2); $s.TypeText("제목 하나"); $s.TypeParagraph()
  $s.Style = $d.Styles.Item(-3); $s.TypeText("제목 둘"); $s.TypeParagraph()
  $s.Style = $d.Styles.Item(-1)
  $s.TypeText("보통 ")
  $s.Font.Bold = 1; $s.TypeText("굵게"); $s.Font.Bold = 0
  $s.Font.Color = 255; $s.TypeText(" 빨강"); $s.Font.Color = -16777216
  $a = $s.Start; $s.TypeText(" 형광"); $d.Range($a, $s.Start).HighlightColorIndex = 7
  $s.TypeParagraph()
  # 글머리 2단계 → 번호 2단계
  $s.Range.ListFormat.ApplyBulletDefault(); $s.TypeText("글머리 하나"); $s.TypeParagraph()
  $s.Range.SetListLevel(2); $s.TypeText("글머리 둘째 단계"); $s.TypeParagraph()
  $s.Range.ListFormat.RemoveNumbers(); $s.TypeParagraph()
  $s.Range.ListFormat.ApplyNumberDefault(); $s.TypeText("번호 하나"); $s.TypeParagraph()
  $s.Range.SetListLevel(2); $s.TypeText("번호 둘째 단계"); $s.TypeParagraph()
  $s.Range.ListFormat.RemoveNumbers()
  $s.TypeText("표 앞 문단"); $s.TypeParagraph()
  # 3×3 표 - (1,1)+(1,2) 가로 병합 · (2,3)+(3,3) 세로 병합
  $t = $d.Tables.Add($s.Range, 3, 3)
  for ($r = 1; $r -le 3; $r++) { for ($c = 1; $c -le 3; $c++) { $t.Cell($r, $c).Range.Text = "칸$r$c" } }
  $t.Cell(1, 1).Merge($t.Cell(1, 2))
  $t.Cell(2, 3).Merge($t.Cell(3, 3))
  $s.EndKey(6) | Out-Null
  # 둘째 표(5c4f9b2 - 표 너비 % · 가운데 · 행 최소 높이 · 정확한 높이 · 칸 세로 가운데) - 본문 너비 60% · 1행 최소 34pt(≈12mm) · 2행 정확히 20pt(≈7.1mm - 최소 높이로 읽는다) · (2,2) 세로 가운데
  $s.TypeParagraph(); $s.TypeText("둘째 표 앞"); $s.TypeParagraph()
  $t2 = $d.Tables.Add($s.Range, 2, 2)
  for ($r = 1; $r -le 2; $r++) { for ($c = 1; $c -le 2; $c++) { $t2.Cell($r, $c).Range.Text = "너비$r$c" } }
  $t2.PreferredWidthType = 2; $t2.PreferredWidth = 60   # wdPreferredWidthPercent
  $t2.Rows.Alignment = 1                                # wdAlignRowCenter
  $t2.Rows.Item(1).HeightRule = 1; $t2.Rows.Item(1).Height = 34   # wdRowHeightAtLeast
  $t2.Rows.Item(2).HeightRule = 2; $t2.Rows.Item(2).Height = 20   # wdRowHeightExactly
  $t2.Cell(2, 2).VerticalAlignment = 1                  # wdCellAlignVerticalCenter
  # 칸 테두리(PG-123) - (1,1) 아래 1.5pt 굵게. '선 없음'은 넣지 않는다 - 선 없는 표에서는 Word 가 tcBorders 에 적지 않고, 칸 선을 켠 뒤 한 변만 꺼도 그 변을 빼고 적을 뿐 nil 을 쓰지 않는다(2026-11-30 확인) - nil 가져오기는 page_import_test 왕복에서
  $b11 = $t2.Cell(1, 1).Borders.Item(-3); $b11.LineStyle = 1; $b11.LineWidth = 12   # wdBorderBottom · wdLineStyleSingle · wdLineWidth150pt
  $s.EndKey(6) | Out-Null
  $s.TypeParagraph(); $s.TypeText("그림 앞"); $s.TypeParagraph()
  # 그림 - 작은 png 를 만들어 글자처럼 넣는다
  Add-Type -AssemblyName System.Drawing
  $png = [System.IO.Path]::ChangeExtension($path, ".png")
  $bmp = New-Object System.Drawing.Bitmap 120, 60
  $g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::FromArgb(200, 85, 61)); $g.Dispose()
  $bmp.Save($png, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
  $s.InlineShapes.AddPicture($png) | Out-Null
  $s.TypeParagraph()
  # 글자처럼(PG-126) - 글 사이에 inline 그림이 있는 문단 → 그림 조각(글이 없는 위 문단의 그림은 그림 블록 그대로)
  $s.TypeText("글 사이 ")
  $s.InlineShapes.AddPicture($png) | Out-Null
  $s.TypeText(" 그림 뒤 글")
  $s.TypeParagraph()
  # 떠 있는 그림 2개(d1dc664) - 문단 기준 · 글 뒤(90×45pt · 왼쪽 60pt · 위 6pt) / 문단 기준 · 위아래 둘러싸기(80×40pt · 0 · 0)
  $s.TypeText("떠 있는 그림 문단")
  $g1 = $s.InlineShapes.AddPicture($png).ConvertToShape(); $g1.LockAspectRatio = 0; $g1.Width = 90; $g1.Height = 45   # 그 문단에 매인다(Shapes.AddPicture 의 Anchor 인자는 이 PC 의 자동화에서 무시되어 첫 문단에 매였다)
  $g1.WrapFormat.Type = 5; $g1.RelativeHorizontalPosition = 2; $g1.RelativeVerticalPosition = 2; $g1.Left = 60; $g1.Top = 6   # wdWrapBehind · 열 · 문단
  $s.TypeParagraph()
  $s.TypeText("위아래 그림 문단")
  $g2 = $s.InlineShapes.AddPicture($png).ConvertToShape(); $g2.LockAspectRatio = 0; $g2.Width = 80; $g2.Height = 40
  $g2.WrapFormat.Type = 4; $g2.RelativeHorizontalPosition = 2; $g2.RelativeVerticalPosition = 2; $g2.Left = 0; $g2.Top = 0   # wdWrapTopBottom
  $s.TypeParagraph()
  # 옆으로 흐름(2cf1c00) - 정사각형 둘러싸기 그림 2개: 왼쪽 맞춤(60×40pt) / 오른쪽 맞춤(50×30pt · 위 4pt) - 문단 기준
  $s.TypeText("옆 흐름 왼쪽 문단 - 그림 옆으로 글이 흐르는지 보는 문단입니다.")
  $g3 = $s.InlineShapes.AddPicture($png).ConvertToShape(); $g3.LockAspectRatio = 0; $g3.Width = 60; $g3.Height = 40
  $g3.WrapFormat.Type = 0; $g3.RelativeHorizontalPosition = 2; $g3.RelativeVerticalPosition = 2; $g3.Left = -999998; $g3.Top = 0   # wdWrapSquare · wdShapeLeft
  $s.TypeParagraph()
  $s.TypeText("옆 흐름 오른쪽 문단 - 그림이 오른쪽에 놓이는 문단입니다.")
  $g4 = $s.InlineShapes.AddPicture($png).ConvertToShape(); $g4.LockAspectRatio = 0; $g4.Width = 50; $g4.Height = 30
  $g4.WrapFormat.Type = 0; $g4.RelativeHorizontalPosition = 2; $g4.RelativeVerticalPosition = 2; $g4.Left = -999996; $g4.Top = 4   # wdWrapSquare · wdShapeRight
  $s.TypeParagraph()
  $s.TypeText("각주가 붙는 문단")
  $fn = $d.Footnotes.Add($s.Range); $fn.Range.Text = "각주 글"
  $s.EndKey(6) | Out-Null
  $s.TypeParagraph()
  $s.InsertBreak(7)  # wdPageBreak
  $s.TypeText("둘째 쪽 문단")
  # 머리말 글 + 쪽 번호 필드
  $h = $d.Sections.Item(1).Headers.Item(1).Range
  $h.Text = "머리말 글 "
  $h.Collapse(0)
  $d.Fields.Add($h, 33) | Out-Null  # wdFieldPage
  # 글 상자(떠 있는 개체)
  $tb = $d.Shapes.AddTextbox(1, 300, 120, 150, 50); $tb.TextFrame.TextRange.Text = "글 상자 글"
  # Word 에서 그림자 · 모서리 조정값을 준 둥근 사각형(msoShapeRoundedRectangle = 5 · e7081d5 - 가져오기 radius · shadow). 회전은 이 PC 의 Word 자동화에서 Rotation 을 적어도 0 으로 남아(XML 에도 없음) 시험하지 못한다
  $rs = $d.Shapes.AddShape(5, 300, 200, 120, 60); $rs.Shadow.Visible = -1; $rs.Adjustments.Item(1) = 0.25
  # 미주 2개(PG-105) - 문서 끝에 문단 둘을 더하고 각 문단 글 끝에 미주(선택은 각주 이야기 안에 있을 수 있어 본문 범위로 건다 - Endnotes.Add 는 본문에만)
  foreach ($pair in @(@("미주가 붙는 문단", "첫 미주 글"), @("둘째 미주 문단", "둘째 미주 글"))) {
    $d.Content.InsertParagraphAfter(); $last = $d.Paragraphs.Item($d.Paragraphs.Count).Range; $last.InsertBefore($pair[0])
    $r = $d.Paragraphs.Item($d.Paragraphs.Count).Range; $r.MoveEnd(1, -1) | Out-Null; $r.Collapse(0)   # wdCharacter · 문단 표시 앞 · wdCollapseEnd
    $en = $d.Endnotes.Add($r); $en.Range.Text = $pair[1]
  }
  # 너비가 다른 2단(PG-101) + 구역이 여럿인 문서의 머리말(ece03ac) - 문서 끝에 이어지는 구역 나누기 뒤 2단 2:1 · 같은 간격 아님. 새 구역의 머리말 · 꼬리말은 '앞과 같게'라 마지막 구역에 머리말 참조가 없다 - 가져오기가 앞 구역의 머리말을 거슬러 찾아야 머리말 글 · 쪽 번호가 들어온다
  $re = $d.Content; $re.Collapse(0); $re.InsertBreak(3)   # wdSectionBreakContinuous
  $sec = $d.Sections.Item($d.Sections.Count); $tc = $sec.PageSetup.TextColumns; $tc.SetCount(2); $tc.EvenlySpaced = 0
  $tw = $sec.PageSetup.PageWidth - $sec.PageSetup.LeftMargin - $sec.PageSetup.RightMargin; $sp = 18
  $tc.Item(2).Width = [Math]::Round(($tw - $sp) / 3, 1); $tc.Item(1).SpaceAfter = $sp; $tc.Item(1).Width = [Math]::Round(($tw - $sp) * 2 / 3, 1)   # 좁은 단 먼저(넓은 단을 먼저 넓히면 합이 쪽 너비를 넘어 Word 가 거절)
  $re2 = $d.Content; $re2.Collapse(0); $re2.InsertAfter("단 너비 구역 문단")
  $d.SaveAs2($path, 16)  # wdFormatXMLDocument
  $d.Close(0)
  Remove-Item -LiteralPath $png -ErrorAction SilentlyContinue
  Write-Output "OK $path"
} catch {
  Write-Output "FAIL $($_.Exception.Message)"
  exit 1
} finally {
  try { $w.Quit(0) } catch { }
  [System.Runtime.InteropServices.Marshal]::ReleaseComObject($w) | Out-Null
}
