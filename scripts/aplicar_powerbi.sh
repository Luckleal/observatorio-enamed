#!/bin/bash
# Cria ou atualiza C:\Observatorio (consultas, dados, medidas, modelo e páginas). Feche o relatório antes. Uso: aplicar_powerbi.sh [página que abre] [curso já escolhido, para teste]
set -e; export PYTHONUTF8=1; D=${DESTINO:-C:/Observatorio}; T=$(mktemp -d); PY="uv run --no-project --python 3.11 python"
[ -e "$D/modelo/observatorio.pbip" ] || $PY scripts/gerar_pbip.py "$D/modelo"   # primeira vez: cria o projeto
mkdir -p $D/powerbi/consultas $D/powerbi/dados; rm -f $D/powerbi/consultas/*.pq $D/powerbi/dados/{resultado_2025,notas_corte}.csv
rm -rf "$D/modelo/observatorio.Report/definition/pages/notas" "$D/modelo/observatorio.SemanticModel/definition/tables/fNotaCorte.tmdl"   # saíram do projeto
cp powerbi/consultas/*.pq $D/powerbi/consultas/; cp powerbi/dados/* $D/powerbi/dados/; cp powerbi/{ROTEIRO.md,medidas.dax,tema.json,mapa.png} $D/powerbi/
$PY scripts/gerar_pbip.py "$(cygpath -m $T)"
cp $T/observatorio.SemanticModel/definition/tables/*.tmdl $D/modelo/observatorio.SemanticModel/definition/tables/
cp $T/observatorio.SemanticModel/definition/{expressions,relationships,model}.tmdl $D/modelo/observatorio.SemanticModel/definition/
$PY scripts/paginas_powerbi.py $D/modelo "${1:-brasil}" ${2:+"$2"}
rm -rf "$T"
