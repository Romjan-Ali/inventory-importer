from odoo import models, fields, api
import requests
import json
import logging

_logger = logging.getLogger(__name__)

class InventoryImport(models.Model):
    _name = 'inventory.import'
    _description = 'Inventory Import Configuration'

    name = fields.Char(string='Name', required=True)
    api_token = fields.Char(string='API Token', required=True)
    api_url = fields.Char(string='API URL', default='http://localhost:3000/api/inventory/odoo-data')
    last_sync = fields.Datetime(string='Last Sync')
    sync_status = fields.Selection([
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('never', 'Never Synced')
    ], string='Sync Status', default='never')
    
    # Imported data
    inventory_title = fields.Char(string='Inventory Title')
    inventory_description = fields.Text(string='Description')
    inventory_category = fields.Char(string='Category')
    total_items = fields.Integer(string='Total Items')
    last_updated = fields.Datetime(string='Last Updated')
    
    # Field configurations
    field_ids = fields.One2many('inventory.field', 'import_id', string='Fields')
    
    # Statistics
    statistic_ids = fields.One2many('inventory.statistic', 'import_id', string='Statistics')

    def import_data(self):
        """Import data from the external API"""
        for record in self:
            try:
                headers = {
                    'X-API-Token': record.api_token,
                    'Content-Type': 'application/json'
                }
                
                response = requests.get(record.api_url, headers=headers, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if data.get('success'):
                        inventory_data = data['data']['inventory']
                        fields_data = data['data']['fields']
                        stats_data = data['data']['aggregated_data']
                        
                        # Update basic inventory info
                        record.write({
                            'inventory_title': inventory_data.get('title'),
                            'inventory_description': inventory_data.get('description'),
                            'inventory_category': inventory_data.get('category'),
                            'total_items': inventory_data.get('itemCount', 0),
                            'last_updated': fields.Datetime.now(),
                            'last_sync': fields.Datetime.now(),
                            'sync_status': 'success'
                        })
                        
                        # Update fields
                        record._update_fields(fields_data)
                        
                        # Update statistics
                        record._update_statistics(stats_data)
                        
                        _logger.info(f"Successfully imported data for {record.name}")
                        
                    else:
                        record.sync_status = 'failed'
                        _logger.error(f"API returned error: {data.get('error')}")
                        
                else:
                    record.sync_status = 'failed'
                    _logger.error(f"API request failed with status {response.status_code}")
                    
            except requests.exceptions.RequestException as e:
                record.sync_status = 'failed'
                _logger.error(f"Request failed: {str(e)}")
            except Exception as e:
                record.sync_status = 'failed'
                _logger.error(f"Unexpected error: {str(e)}")

    def _update_fields(self, fields_data):
        """Update field configurations"""
        # Clear existing fields
        self.field_ids.unlink()
        
        for field_data in fields_data:
            self.env['inventory.field'].create({
                'import_id': self.id,
                'name': field_data.get('name'),
                'field_type': field_data.get('type'),
                'description': field_data.get('description'),
            })

    def _update_statistics(self, stats_data):
        """Update statistics"""
        # Clear existing statistics
        self.statistic_ids.unlink()
        
        # Numeric field statistics
        for numeric_stat in stats_data.get('numeric_fields', []):
            self.env['inventory.statistic'].create({
                'import_id': self.id,
                'statistic_type': 'numeric',
                'field_name': numeric_stat.get('fieldName'),
                'average_value': numeric_stat.get('average'),
                'min_value': numeric_stat.get('min'),
                'max_value': numeric_stat.get('max'),
                'count': numeric_stat.get('count'),
            })
        
        # String field statistics (most frequent values)
        for string_stat in stats_data.get('string_fields', []):
            most_frequent = string_stat.get('mostFrequent', [])
            if most_frequent:
                top_value = most_frequent[0]
                self.env['inventory.statistic'].create({
                    'import_id': self.id,
                    'statistic_type': 'string',
                    'field_name': string_stat.get('fieldName'),
                    'most_frequent_value': top_value.get('value'),
                    'frequency_count': top_value.get('count'),
                    'frequency_percentage': top_value.get('percentage'),
                    'unique_values_count': string_stat.get('uniqueValues'),
                })
        
        # Boolean field statistics
        for bool_stat in stats_data.get('boolean_fields', []):
            self.env['inventory.statistic'].create({
                'import_id': self.id,
                'statistic_type': 'boolean',
                'field_name': bool_stat.get('fieldName'),
                'true_count': bool_stat.get('trueCount'),
                'false_count': bool_stat.get('falseCount'),
                'true_percentage': bool_stat.get('truePercentage'),
            })
        
        # Overview statistics
        overview = stats_data.get('overview', {})
        self.env['inventory.statistic'].create({
            'import_id': self.id,
            'statistic_type': 'overview',
            'field_name': 'Overview',
            'total_items': overview.get('totalItems'),
            'active_fields_count': overview.get('activeFields'),
            'completion_rate': overview.get('overallCompletionRate'),
        })


class InventoryField(models.Model):
    _name = 'inventory.field'
    _description = 'Inventory Field Configuration'

    import_id = fields.Many2one('inventory.import', string='Inventory Import')
    name = fields.Char(string='Field Name', required=True)
    field_type = fields.Selection([
        ('string', 'String'),
        ('number', 'Number'),
        ('boolean', 'Boolean'),
        ('text', 'Text')
    ], string='Field Type')
    description = fields.Text(string='Description')


class InventoryStatistic(models.Model):
    _name = 'inventory.statistic'
    _description = 'Inventory Statistics'

    import_id = fields.Many2one('inventory.import', string='Inventory Import')
    statistic_type = fields.Selection([
        ('numeric', 'Numeric'),
        ('string', 'String'),
        ('boolean', 'Boolean'),
        ('overview', 'Overview')
    ], string='Statistic Type')
    field_name = fields.Char(string='Field Name')
    average_value = fields.Float(string='Average')
    min_value = fields.Float(string='Minimum')
    max_value = fields.Float(string='Maximum')
    count = fields.Integer(string='Count')
    most_frequent_value = fields.Char(string='Most Frequent Value')
    frequency_count = fields.Integer(string='Frequency Count')
    frequency_percentage = fields.Float(string='Frequency Percentage')
    unique_values_count = fields.Integer(string='Unique Values')
    true_count = fields.Integer(string='True Count')
    false_count = fields.Integer(string='False Count')
    true_percentage = fields.Float(string='True Percentage')
    total_items = fields.Integer(string='Total Items')
    active_fields_count = fields.Integer(string='Active Fields Count')
    completion_rate = fields.Float(string='Completion Rate %')