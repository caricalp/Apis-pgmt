WITH metricas_gerais AS (
    SELECT 
        ROUND(
            (COUNT(CASE WHEN codigo_resultado BETWEEN 200 AND 299 THEN 1 END) * 100.0) / 
            NULLIF(COUNT(*), 0), 1
        ) AS disponibilidade,
        COUNT(*) AS transacoes,
        COALESCE(SUM(CASE WHEN codigo_resultado BETWEEN 200 AND 299 THEN valor ELSE 0 END), 0) AS autorizado,
        ROUND(
            (COUNT(CASE WHEN banco = 'Mazebank' AND codigo_resultado BETWEEN 200 AND 299 THEN 1 END) * 100.0) / 
            NULLIF(COUNT(CASE WHEN banco = 'Mazebank' THEN 1 END), 0), 1
        ) AS maze_disp,
        ROUND(
            (COUNT(CASE WHEN banco = 'UnionDepository' AND codigo_resultado BETWEEN 200 AND 299 THEN 1 END) * 100.0) / 
            NULLIF(COUNT(CASE WHEN banco = 'UnionDepository' THEN 1 END), 0), 1
        ) AS union_disp,
        ROUND(
            (COUNT(CASE WHEN banco = 'Fleecabank' AND codigo_resultado BETWEEN 200 AND 299 THEN 1 END) * 100.0) / 
            NULLIF(COUNT(CASE WHEN banco = 'Fleecabank' THEN 1 END), 0), 1
        ) AS fleeca_disp,
        COALESCE(SUM(CASE WHEN banco = 'Mazebank' AND codigo_resultado BETWEEN 200 AND 299 THEN valor ELSE 0 END), 0) AS maze_valor,
        COALESCE(SUM(CASE WHEN banco = 'Fleecabank' AND codigo_resultado BETWEEN 200 AND 299 THEN valor ELSE 0 END), 0) AS fleeca_valor,
        COUNT(CASE WHEN codigo_resultado = 500 OR codigo_resultado = 503 THEN 1 END) AS recusa_alarme,
        COUNT(CASE WHEN codigo_resultado = 502 OR codigo_resultado = 504 THEN 1 END) AS recusa_cofre,
        COUNT(CASE WHEN codigo_resultado BETWEEN 400 AND 403 THEN 1 END) AS recusa_cartao,
        COUNT(CASE WHEN codigo_resultado = 429 THEN 1 END) AS recusa_lspd
    FROM transacoes_bancos
    WHERE $__timeFilter(data_inicio)
),
status_recente AS (
    SELECT 
        nivel_procurado AS "TPM",
        status_sistema AS union_status
    FROM status_heist
    ORDER BY timestamp_registro DESC
    LIMIT 1
)
SELECT 
    m.*,
    COALESCE(s."TPM", 0) AS "TPM",
    COALESCE(s.union_status, 'Offline') AS union_status
FROM metricas_gerais m
LEFT JOIN status_recente s ON TRUE;
