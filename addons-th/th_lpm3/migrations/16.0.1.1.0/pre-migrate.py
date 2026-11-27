def migrate(cr, version):
    """Clear legacy LPM3 catalog IDs before changing their comodels to LPM."""
    cr.execute(
        """
        UPDATE th_lpm3_warehouse_request
           SET th_origin = NULL,
               th_major = NULL,
               th_project_template = NULL
        """
    )
