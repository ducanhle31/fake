{
    "name": "Base Import Async Extended",
    "version": "1.0",
    "depends": ["base_import_async"],
    "assets": {
        "web.assets_backend": [
            "th_base_import_async/static/src/js/import_patch.js",
            "th_base_import_async/static/src/xml/import_patch.xml",
        ],
    },
    "installable": True,
    "application": False,
}
