SELECT $__timeGroupAlias(data_inicio, '1m'),
  AVG(tempo_resposta_ms) AS "Média",
  percentile_cont(0.95) WITHIN GROUP (ORDER BY tempo_resposta_ms) AS "p95",
  MAX(tempo_resposta_ms) AS "Máximo"
FROM transacoes_bancos
WHERE $__timeFilter(data_inicio)
  AND banco = 'Maze Bank'
  AND tempo_resposta_ms IS NOT NULL
GROUP BY time
ORDER BY time;
