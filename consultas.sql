SELECT 'marcas' AS tabela, count(*) AS linhas FROM marcas
UNION ALL SELECT 'clientes', count(*) FROM clientes
UNION ALL SELECT 'lojas',    count(*) FROM lojas
UNION ALL SELECT 'pedidos',  count(*) FROM pedidos;

SELECT p.id_pedido, p.data, p.tempo_preparo, p.preparacao_atrasada, p.nota,
       c.id_cliente,
       l.id_loja, l.nome AS loja_nome, l.cidade,
       m.id_marca, m.nome AS marca_nome
FROM pedidos p
JOIN clientes c ON c.id_cliente = p.id_cliente
JOIN lojas    l ON l.id_loja    = p.id_loja
JOIN marcas   m ON m.id_marca   = l.id_marca
ORDER BY p.id_pedido;

SELECT p.id_pedido
FROM pedidos p
LEFT JOIN lojas    l ON l.id_loja    = p.id_loja
LEFT JOIN clientes c ON c.id_cliente = p.id_cliente
WHERE l.id_loja IS NULL OR c.id_cliente IS NULL;

SELECT c.id_cliente
FROM clientes c
LEFT JOIN pedidos p ON p.id_cliente = c.id_cliente
WHERE p.id_pedido IS NULL;

WITH loja_dia AS (
    SELECT id_loja, data,
           count(*)    AS pedidos,
           count(nota) AS avaliacoes
    FROM pedidos
    GROUP BY id_loja, data
)
SELECT CASE WHEN pedidos <= 5  THEN '1-5'
            WHEN pedidos <= 10 THEN '6-10'
            WHEN pedidos <= 15 THEN '11-15'
            WHEN pedidos <= 20 THEN '16-20'
            ELSE '21+' END                         AS faixa_pedidos,
       count(*)                                    AS dias,
       count(*) FILTER (WHERE avaliacoes > 0)      AS com_nota,
       avg((avaliacoes > 0)::int)                  AS chance
FROM loja_dia
GROUP BY 1
ORDER BY min(pedidos);

SELECT tempo_preparo
FROM pedidos
WHERE tempo_preparo IS NOT NULL;

SELECT percentile_cont(0.5)  WITHIN GROUP (ORDER BY tempo_preparo) AS mediana,
       percentile_cont(0.99) WITHIN GROUP (ORDER BY tempo_preparo) AS p99
FROM pedidos
WHERE tempo_preparo IS NOT NULL;

SELECT CASE WHEN tempo_preparo <= 10 THEN '0-10'
            WHEN tempo_preparo <= 20 THEN '11-20'
            WHEN tempo_preparo <= 30 THEN '21-30'
            WHEN tempo_preparo <= 40 THEN '31-40'
            ELSE '41+' END                         AS faixa_preparo,
       count(*)                                    AS pedidos,
       count(nota)                                 AS avaliacoes,
       count(*) FILTER (WHERE nota = 5)            AS nota_5,
       avg(nota)                                   AS nota_media,
       avg(preparacao_atrasada::int)               AS taxa_atraso
FROM pedidos
WHERE tempo_preparo IS NOT NULL
GROUP BY 1
ORDER BY min(tempo_preparo);
