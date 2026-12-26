// Dimensão: especialidades das duas edições do Enare, para um só filtro valer nas notas e nas vagas.
let
    Todas = Table.Combine({Table.SelectColumns(fNotaResidencia, {"especialidade"}), Table.SelectColumns(fVagasEnare, {"especialidade"})}),
    Unicas = Table.Distinct(Todas)
in
    Unicas
