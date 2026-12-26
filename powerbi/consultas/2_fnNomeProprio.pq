// "UNIVERSIDADE FEDERAL DO AMAZONAS" vira "Universidade Federal do Amazonas"
(texto as nullable text) as nullable text =>
let
    Menores = {"de", "da", "do", "das", "dos", "e", "em", "a", "o", "para"},
    Palavras = List.Select(Text.Split(Text.Lower(Text.Trim(texto)), " "), each _ <> ""),
    Ajustadas = List.Transform(
        List.Positions(Palavras),
        (i) =>
            if i > 0 and List.Contains(Menores, Palavras{i}) then Palavras{i}
            else Text.Upper(Text.Start(Palavras{i}, 1)) & Text.Middle(Palavras{i}, 1)
    ),
    Resultado = if texto = null then null else Text.Combine(Ajustadas, " ")
in
    Resultado
