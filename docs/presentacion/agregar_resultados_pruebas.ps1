param([string]$pptx, [string]$out = ".")
$ErrorActionPreference = "Stop"
# Agrega la diapositiva "User Testing Results" despues de "Short Video".
# Uso: pwsh .\agregar_resultados_pruebas.ps1 -pptx <presentacion.pptx> [-out <carpeta para la vista previa>]
# Datos: formulario de la prueba virtual (3 respuestas, noviembre 2026).
function C($hex) { $r=[Convert]::ToInt32($hex.Substring(0,2),16); $g=[Convert]::ToInt32($hex.Substring(2,2),16); $b=[Convert]::ToInt32($hex.Substring(4,2),16); return $r + 256*$g + 65536*$b }
$TEAL=C "156D74"; $TEAL_CL=C "ECF8F8"; $ROJO=C "B91C1C"; $ROJO_CL=C "FEF2F2"; $VERDE=C "047857"; $VERDE_CL=C "ECFDF5"; $TINTA=C "0F172A"; $GRIS=C "475569"; $BORDE=C "CBD5E1"; $FONDO=C "F8FAFC"

function Caja($s, $x, $y, $w, $h, $relleno, $borde, $lineas, $alinear=2) {
  $sh = $s.Shapes.AddShape(5, $x, $y, $w, $h)   # rectangulo redondeado
  $sh.Adjustments.Item(1) = 0.12
  $sh.Fill.Solid(); $sh.Fill.ForeColor.RGB = $relleno
  $sh.Line.ForeColor.RGB = $borde; $sh.Line.Weight = 1.25
  $sh.Shadow.Visible = 0
  $tf = $sh.TextFrame2
  $tf.WordWrap = -1; $tf.VerticalAnchor = 3
  $tf.MarginLeft = 10; $tf.MarginRight = 10; $tf.MarginTop = 6; $tf.MarginBottom = 6
  $tf.TextRange.Text = ($lineas | ForEach-Object { $_[0] }) -join "`r"
  for ($i = 0; $i -lt $lineas.Count; $i++) {
    $p = $tf.TextRange.Paragraphs($i + 1)
    $p.ParagraphFormat.Alignment = $alinear
    $p.Font.Size = $lineas[$i][1]; $p.Font.Bold = [int]$lineas[$i][2]; $p.Font.Fill.ForeColor.RGB = $lineas[$i][3]
    $p.ParagraphFormat.SpaceAfter = 2
    $p.LanguageID = 12298   # es-EC
  }
  return $sh
}

$app = New-Object -ComObject PowerPoint.Application
$antes = $app.Presentations.Count
try {
  $p = $app.Presentations.Open($pptx, $false, $false, $false)
  $video = $null
  foreach ($s in $p.Slides) { if ($s.Shapes.HasTitle -and $s.Shapes.Title.TextFrame.TextRange.Text.Trim() -eq "Short Video") { $video = $s } }
  $n = $video.Duplicate().Item(1)          # queda justo despues de "Short Video"
  $n.Shapes.Title.TextFrame.TextRange.Text = "User Testing Results"
  foreach ($sh in @($n.Shapes)) {
    if ($sh.Type -eq 14 -and $sh.PlaceholderFormat.Type -eq 7) {
      $sh.TextFrame.TextRange.Text = "Prueba virtual · 3 estudiantes de Ingeniería Biomédica con prácticas en equipos médicos · computadora, celular y ambos"
      $sh.TextFrame.TextRange.Font.Italic = -1
      $sh.TextFrame.TextRange.Font.Size = 16
      $sh.Width = 828; $sh.Height = 30
    }
  }
  # Tres indicadores
  $y = 150; $w = 260; $h = 150; $gap = 24; $x = 66
  $kpis = @(
    @("3 de 3", "completaron todas las tareas sin ayuda", $VERDE, $VERDE_CL),
    @("2 de 4", "dificultad percibida (1 = fácil, 4 = difícil): los 3 marcaron 2", $TEAL, $TEAL_CL),
    @("3 de 3", "pagarían por una app con estas funciones", $TEAL, $TEAL_CL)
  )
  foreach ($k in $kpis) {
    $null = Caja $n $x $y $w $h $k[3] $k[2] @(@($k[0], 44, $true, $k[2]), @($k[1], 14, $false, $TINTA))
    $x += $w + $gap
  }
  # Lo mas dificil / lo mas facil
  $y2 = 322; $w2 = 402; $h2 = 112
  $null = Caja $n 66 $y2 $w2 $h2 $ROJO_CL $ROJO @(
    @("Lo más difícil", 15, $true, $ROJO),
    @("Ubicar dónde está cada opción (2 de 3)", 13, $false, $TINTA),
    @("Pasar de «Mantenimiento» a «Operativo» (1 de 3)", 13, $false, $TINTA))
  $null = Caja $n (66 + $w2 + 24) $y2 $w2 $h2 $VERDE_CL $VERDE @(
    @("Lo más fácil", 15, $true, $VERDE),
    @("Agregar equipos nuevos", 13, $false, $TINTA),
    @("Cambiar el estado de los equipos y acceder a las funciones", 13, $false, $TINTA))
  # Nota de alcance
  $tb = $n.Shapes.AddTextbox(1, 66, 448, 828, 26)
  $tb.TextFrame2.TextRange.Text = "Muestra pequeña: valida la usabilidad, no el mercado. Respuestas en «Prueba BioMedManager (respuestas).xlsx»."
  $tb.TextFrame2.TextRange.Font.Size = 12; $tb.TextFrame2.TextRange.Font.Italic = -1
  $tb.TextFrame2.TextRange.Font.Fill.ForeColor.RGB = $GRIS
  $tb.TextFrame2.TextRange.ParagraphFormat.Alignment = 2
  $tb.TextFrame2.TextRange.LanguageID = 12298
  $n.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange.Text = "Resultados reales del formulario: 3 respuestas, todas de estudiantes de Ingeniería Biomédica con prácticas en equipos médicos. Todos completaron las tareas, calificaron la dificultad con 2 sobre 4 y dijeron que pagarían. Es una muestra pequeña: respalda la usabilidad y es una primera señal para la hipótesis de ingresos del Canvas, no una validación de mercado."
  $p.Save()
  "diapositiva nueva: " + $n.SlideIndex + " de " + $p.Slides.Count
  $n.Export("$out\nueva.png", "PNG", 1280, 720)
  $p.Close()
} finally { if ($antes -eq 0 -and $app.Presentations.Count -eq 0) { $app.Quit() } }
