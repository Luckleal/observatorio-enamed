# Consulta (so leitura) o modelo aberto no Power BI Desktop e roda a autoconferencia de medidas.dax
$ErrorActionPreference = 'Stop'
$bin = (Get-AppxPackage *PowerBIDesktop*).InstallLocation + '\bin'
try { Add-Type -Path "$bin\Microsoft.PowerBI.AdomdClient.dll" } catch { }
$pbi = Get-Process PBIDesktop | Where-Object { $_.MainWindowTitle -match 'observatorio' } | Select-Object -First 1
$srv = Get-CimInstance Win32_Process -Filter "Name='msmdsrv.exe'" | Where-Object ParentProcessId -eq $pbi.Id
$porta = (Get-NetTCPConnection -OwningProcess $srv.ProcessId -State Listen).LocalPort | Select-Object -First 1
$c = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$porta"); $c.Open()
function Read-Dax($titulo, $q) {
  "--- $titulo"
  try { $m = $c.CreateCommand(); $m.CommandText = $q; $r = $m.ExecuteReader()
    while ($r.Read()) { (0..($r.FieldCount - 1) | ForEach-Object { $r[$_] }) -join ' | ' }; $r.Close() } catch { "ERRO: " + $_.Exception.Message }
}
$t = [IO.File]::ReadAllText('C:\Observatorio\powerbi\medidas.dax', [Text.Encoding]::UTF8)
Read-Dax 'autoconferencia (medidas coladas)' $t
Read-Dax 'autoconferencia (medidas do modelo)' $t.Substring($t.IndexOf('EVALUATE'))
Read-Dax 'UFAM' 'EVALUATE CALCULATETABLE(ROW("a",[Conceito do curso],"b",[% proficientes],"c",[Leitura do curso]), dCurso[co_curso]=389, fResultado[ano]=2026)'
$q = 'EVALUATE CALCULATETABLE(ADDCOLUMNS(dArea,"a",[% acertos],"l",[Leitura da ' + [char]225 + 'rea]), dCurso[co_curso]=389)'
Read-Dax 'UFAM por area' $q
Read-Dax 'cursos por conceito' 'EVALUATE CALCULATETABLE(ADDCOLUMNS(VALUES(fResultado[conceito]),"n",[Cursos com conceito]), fResultado[ano]=2026) ORDER BY fResultado[conceito]'
Read-Dax 'mediana por categoria' 'EVALUATE CALCULATETABLE(ADDCOLUMNS(VALUES(dCurso[no_categoria]),"m",[Mediana dos cursos]), fResultado[ano]=2026)'
Read-Dax 'nomes' 'EVALUATE TOPN(4, SELECTCOLUMNS(dCurso,"c",dCurso[curso]))'
Read-Dax 'oculto e sem nome' ('EVALUATE CALCULATETABLE(ROW("a",[Aviso das ' + [char]225 + 'reas],"b",[Conceito do curso]), dCurso[co_curso]=1107)')
Read-Dax 'sem ano (deve ficar vazio)' 'EVALUATE ROW("x",[% proficientes])'
$c.Close()
