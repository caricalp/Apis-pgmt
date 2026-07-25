SELECT $__timeGroupAlias(data_inicio, '1m'),
  AVG(tempo_resposta_ms) AS "Tempo médio"
FROM transacoes_bancos
WHERE $__timeFilter(data_inicio)
  AND banco = 'Mazebank'
  AND tempo_resposta_ms IS NOT NULL
GROUP BY time
ORDER BY time;
