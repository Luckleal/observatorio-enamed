// Fato à parte: nota de corte da residência médica no Enare 2025/2026, por programa. Só ampla concorrência e nenhum dado de pessoas.
// Nota vazia nunca é zero: a coluna situacao diz o motivo. nota_ultimo é a do último convocado da lista de espera; vazia, não diz por quê. Liga ao hospital e à especialidade, nunca aos cursos: residência é outra seleção, para quem já se formou.
let
    Fonte = Csv.Document(File.Contents(PastaProjeto & "dados\notas_residencia.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Vazios = Table.ReplaceValue(Cabecalho, "", null, Replacer.ReplaceValue, {"nota_corte", "nota_ultimo", "qt_convocados", "classificacao_sociedade"}),
    Tipos = Table.TransformColumnTypes(Vazios, {
        {"edicao", type text}, {"sg_uf", type text}, {"municipio", type text}, {"instituicao", type text}, {"cenario", type text}, {"tipo", type text},
        {"especialidade", type text}, {"qt_vagas", Int64.Type}, {"qt_vagas_ampla", Int64.Type}, {"qt_reserva", Int64.Type}, {"nota_corte", type number},
        {"qt_ocupadas_ampla", Int64.Type}, {"situacao", type text}, {"municipio_uf", type text},
        {"hospital", type text}, {"hospital_local", type text},
        {"corte_bonus", Int64.Type}, {"ultimo_bonus", Int64.Type},
        {"nota_ultimo", type number}, {"qt_convocados", Int64.Type}, {"classificacao_sociedade", type text}
    }, "en-US")
in
    Tipos
