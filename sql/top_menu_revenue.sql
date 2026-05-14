-- Задание 9: топ блюд по выручке за последние 30 дней (PostgreSQL-совместимый вариант).
-- Логика: только оплаченные заказы (paid_at не NULL), группировка по позиции меню,
-- сумма quantity * unit_price как выручка по строке заказа.

SELECT
    mi.id AS menu_item_id,
    mi.name,
    mi.sku,
    COALESCE(SUM(ol.quantity), 0) AS units_sold,
    COALESCE(SUM(ol.quantity * ol.unit_price), 0) AS revenue
FROM menu_items mi
JOIN order_lines ol ON ol.menu_item_id = mi.id
JOIN orders o ON o.id = ol.order_id
WHERE o.paid_at IS NOT NULL
  AND o.paid_at >= NOW() AT TIME ZONE 'utc' - INTERVAL '30 days'
GROUP BY mi.id, mi.name, mi.sku
ORDER BY revenue DESC
LIMIT 10;
