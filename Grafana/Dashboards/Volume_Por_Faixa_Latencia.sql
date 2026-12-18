SELECT
  COUNT(CASE WHEN tempo_resposta_ms < 250 THEN 1 END) AS "< 250ms",
  COUNT(CASE WHEN tempo_resposta_ms >= 250 AND tempo_resposta_ms < 500 THEN 1 END) AS "250-500ms",
  COUNT(CASE WHEN tempo_resposta_ms >= 500 AND tempo_resposta_ms < 1000 THEN 1 END) AS "500ms-1s",
  COUNT(CASE WHEN tempo_resposta_ms >= 1000 AND tempo_resposta_ms < 2000 THEN 1 END) AS "1s-2s",
  COUNT(CASE WHEN tempo_resposta_ms >= 2000 AND tempo_resposta_ms < 3000 THEN 1 END) AS "2s-3s",
  COUNT(CASE WHEN tempo_resposta_ms >= 3000 THEN 1 END) AS "> 3s"
FROM transacoes_bancos
WHERE $__timeFilter(data_inicio)
  AND banco = 'Mazebank';
