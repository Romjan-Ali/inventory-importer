{
    'name': 'Inventory Importer',
    'version': '1.0',
    'summary': 'Import inventory data from external API',
    'category': 'Inventory',
    'author': 'Romjan Ali',
    'website': 'https://romjan-ali.vercel.app',
    'depends': ['base', 'web', 'stock'],
    'data': [
        'security/ir.model.access.csv',
        'views/inventory_import_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'external_dependencies': {
        'python': ['requests'],
    },
}