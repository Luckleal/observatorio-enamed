// Dimensão: as 7 áreas e a referência nacional de cada uma.
let
    Colunas = Table.SelectColumns(fArea, {"nr_area", "no_area", "pc_brasil"}),
    Unicas = Table.Distinct(Colunas, {"nr_area"})
in
    Unicas
