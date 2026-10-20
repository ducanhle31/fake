def migrate(cr, version):
    """Preserve the former single major when moving to a multi-major field."""
    cr.execute(
        """
        SELECT 1
          FROM information_schema.columns
         WHERE table_name = 'th_lpm3_warehouse_request'
           AND column_name = 'th_major'
        """
    )
    if not cr.fetchone():
        return

    cr.execute(
        """
        INSERT INTO th_lpm3_warehouse_request_major_rel (request_id, major_id)
             SELECT id, th_major
               FROM th_lpm3_warehouse_request
              WHERE th_major IS NOT NULL
        ON CONFLICT DO NOTHING
        """
    )
