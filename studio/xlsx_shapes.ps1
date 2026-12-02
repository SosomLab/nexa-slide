# 엑셀 파일의 도형(그림·도형 묶음)을 PNG 로 떠낸다 - sheet_theme.py import 가 부른다(Windows + Excel 이 있을 때만).
# 원본은 읽기 전용으로 열고 저장하지 않는다. 결과: OutDir\shape-<시트번호>-<순번>.png 와 OutDir\shapes.json(UTF-8, 도형마다 시트·이름·종류·셀·위치·크기 pt·글).
# 한글 경로·글이 콘솔 코드 페이지에 깨지지 않게 결과는 파일로 쓴다. 이 파일은 BOM 이 있어야 pwsh 가 한글 주석을 바르게 읽는다.
param([Parameter(Mandatory = $true)][string]$Xlsx, [Parameter(Mandatory = $true)][string]$OutDir, [double]$Zoom = 4, [switch]$WithText)  # -WithText: 글 상자도(PowerShell 변수는 대소문자를 가리지 않아 $text 와 다른 이름) 그림으로(엑셀 가져오기 - 표지 제목 등)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$xl = New-Object -ComObject Excel.Application
$xl.Visible = $false; $xl.DisplayAlerts = $false; $xl.ScreenUpdating = $false
# 내가 띄운 Excel 의 PID 를 창 핸들로 정확히 잡아 둔다(이름으로 찾지 않는다 - 사용자가 열어 둔 Excel 을 건드리지 않게). 끝에서 이 PID 가 남아 있으면 이것만 끝낸다.
# 호출 쪽이 시간 상한으로 이 스크립트를 죽일 때도 쓸 수 있게 OutDir\excel.pid 에 적는다(정상으로 끝나면 지운다).
$xlPid = 0
try {
  Add-Type -Namespace NexaSlide -Name Win -MemberDefinition '[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);' -ErrorAction Stop
  $p0 = [uint32]0; [NexaSlide.Win]::GetWindowThreadProcessId([IntPtr]$xl.Hwnd, [ref]$p0) | Out-Null
  $pr = if ($p0) { Get-Process -Id $p0 -ErrorAction SilentlyContinue } else { $null }
  if ($pr -and $pr.ProcessName -eq "EXCEL") { $xlPid = [int]$p0; [System.IO.File]::WriteAllText((Join-Path $OutDir "excel.pid"), "$xlPid") }
} catch { }
# 가져오는 파일은 남이 만든 것이다 - 자동화로 연 문서는 매크로가 기본으로 켜지므로(AutomationSecurity 1) 강제로 끄고(3 = msoAutomationSecurityForceDisable) 이벤트도 막는다.
# 안 그러면 xlsm 의 Workbook_Open·Auto_Open 이 서버 PC 에서 돈다. 도형을 떠내는 데는 매크로가 필요 없다.
$xl.AutomationSecurity = 3; $xl.EnableEvents = $false
$out = @()
try {
  $wb = $null
  for ($t = 0; $t -lt 5 -and -not $wb; $t++) {  # 막 띄운 Excel 이 준비되기 전에는 Open 이 null 을 돌려줄 때가 있다
    try { $wb = $xl.Workbooks.Open($Xlsx, 0, $true) } catch { }
    if (-not $wb) { Start-Sleep -Milliseconds 800 }
  }
  if (-not $wb) { throw "엑셀 파일을 열지 못했다: $Xlsx" }
  for ($si = 1; $si -le 255; $si++) {  # pwsh 7 에서 COM 컬렉션의 Count·foreach 가 0 으로 보일 때가 있어 Item 이 실패할 때까지 번호로 돈다
    try { $ws = $wb.Worksheets.Item($si) } catch { break }
    if ($ws.Visible -ne -1) { continue }
    $n = $ws.Shapes.Count
    for ($k = 1; $k -le $n; $k++) {
      $sh = $ws.Shapes.Item($k)
      $text = ""
      try { if ($sh.TextFrame2.HasText) { $text = $sh.TextFrame2.TextRange.Text } } catch { }
      $size = 0; $bold = $false
      try { if ($text) { $size = $sh.TextFrame2.TextRange.Font.Size; $bold = [bool]$sh.TextFrame2.TextRange.Font.Bold } } catch { }
      $png = ""
      if ((-not $text -or $WithText) -and $sh.Type -ne 9 -and $sh.Width -gt 4 -and $sh.Height -gt 4) {  # 9 = 선 - 그림·도형 묶음(-WithText 면 글 상자도)만 떠낸다
        try {
          # 벡터(xlPicture)로 복사해 4배 크기 차트에 붙여 PNG 로 - 비트맵 복사는 화면 해상도라 작고, 활성화하지 않은 차트는 빈 그림이 된다
          $sh.CopyPicture(1, -4147)
          $co = $ws.ChartObjects().Add(0, 0, $sh.Width * $Zoom, $sh.Height * $Zoom)
          $co.Activate() | Out-Null
          $co.Chart.ChartArea.Format.Line.Visible = 0
          $co.Chart.ChartArea.Format.Fill.Visible = 0
          $co.Chart.Paste() | Out-Null
          $p = $co.Chart.Shapes.Item($co.Chart.Shapes.Count)
          $p.LockAspectRatio = 0; $p.Left = 0; $p.Top = 0; $p.Width = $sh.Width * $Zoom; $p.Height = $sh.Height * $Zoom
          $png = Join-Path $OutDir ("shape-{0}-{1}.png" -f $si, $k)
          $co.Chart.Export($png, "PNG") | Out-Null
          $co.Delete()
        } catch { $png = "" }
      }
      $tl = $sh.TopLeftCell  # 칸 자체의 위치(pt) - 가져오기가 칸 안 오프셋을 엑셀 기준으로 계산
      $out += [ordered]@{ sheet = $si; sheetName = $ws.Name; name = $sh.Name; type = $sh.Type; cell = $tl.Address($false, $false); cellLeft = [math]::Round($tl.Left, 1); cellTop = [math]::Round($tl.Top, 1);
        left = [math]::Round($sh.Left, 1); top = [math]::Round($sh.Top, 1); width = [math]::Round($sh.Width, 1); height = [math]::Round($sh.Height, 1);
        text = $text; size = $size; bold = $bold; png = $png }
    }
  }
  $wb.Close($false)
} finally {
  # 자식 COM 참조를 먼저 놓는다 - 남아 있으면 Quit 뒤에도 Excel 이 창 없이 떠 있다(로그온이 느려질 만큼 쌓인 적이 있다)
  foreach ($o in @($p, $co, $tl, $sh, $ws, $wb)) { if ($o -and [System.Runtime.InteropServices.Marshal]::IsComObject($o)) { try { [System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($o) | Out-Null } catch { } } }
  $p = $co = $tl = $sh = $ws = $wb = $null
  try { $xl.Quit() } catch { }
  try { [System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($xl) | Out-Null } catch { }
  $xl = $null
  [GC]::Collect(); [GC]::WaitForPendingFinalizers(); [GC]::Collect()
  if ($xlPid) {
    for ($w = 0; $w -lt 25 -and (Get-Process -Id $xlPid -ErrorAction SilentlyContinue); $w++) { Start-Sleep -Milliseconds 200 }  # 스스로 내려갈 때까지 5초
    $left = Get-Process -Id $xlPid -ErrorAction SilentlyContinue
    if ($left -and $left.ProcessName -eq "EXCEL") { try { Stop-Process -Id $xlPid -Force -ErrorAction Stop } catch { } }  # 그래도 남았으면 내가 띄운 그 PID 만
    Remove-Item (Join-Path $OutDir "excel.pid") -ErrorAction SilentlyContinue
  }
}
[System.IO.File]::WriteAllText((Join-Path $OutDir "shapes.json"), (ConvertTo-Json -InputObject @($out) -Compress -Depth 4), [System.Text.UTF8Encoding]::new($false))
