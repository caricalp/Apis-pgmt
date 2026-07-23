SELECT
  $__timeGroupAlias(data_inicio, '1m'),
  SUM(CASE WHEN codigo_resultado BETWEEN 200 AND 299 THEN 1 ELSE 0 END) AS "2xx",
  SUM(CASE WHEN codigo_resultado BETWEEN 400 AND 499 THEN 1 ELSE 0 END) AS "4xx",
  SUM(CASE WHEN codigo_resultado BETWEEN 500 AND 599 THEN 1 ELSE 0 END) AS "5xx"
FROM transacoes_bancos
WHERE
  $__timeFilter(data_inicio)
  AND banco = 'Mazebank'
GROUP BY
  time
ORDER BY
  time;
