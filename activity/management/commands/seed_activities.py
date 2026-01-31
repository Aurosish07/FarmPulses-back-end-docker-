from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import datetime, timedelta
import random
from activity.models import Activity
from farms.models import Farm


class Command(BaseCommand):
    help = 'Seeds the database with 1000+ fake activity records'

    def add_arguments(self, parser):
        parser.add_argument(
            '--farm-id',
            type=int,
            default=1,
            help='Farm ID to create activities for (default: 1)'
        )
        parser.add_argument(
            '--count',
            type=int,
            default=1000,
            help='Number of activities to create (default: 1000)'
        )

    def handle(self, *args, **options):
        farm_id = options['farm_id']
        count = options['count']

        # Check if farm exists
        try:
            farm = Farm.objects.get(id=farm_id)
        except Farm.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'Farm with ID {farm_id} does not exist!'))
            return

        self.stdout.write(self.style.SUCCESS(f'Creating {count} fake activities for farm: {farm.name}'))

        # Activity types
        activity_types = [
            "Plantation",
            "Harvest",
            "Nutrient Management",
            "Crop Protection",
            "Watering",
            "Intercultural",
            "Training and Pruning",
            "Plant Propagation",
        ]

        # Sample data
        plant_names = ["Tomato", "Potato", "Wheat", "Rice", "Corn", "Beans", "Lettuce", "Carrot", "Onion", "Garlic"]
        varieties = ["Hybrid-1", "Organic", "GMO-Free", "Local", "Imported", "Premium", "Standard"]
        vendors = ["Green Farms Ltd", "AgriSupply Co", "Farm Fresh", "Seeds & More", "AgriTech Solutions"]
        nutrients = [
            {"name": "NPK Fertilizer", "quantity": "10kg", "method": "Spray"},
            {"name": "Organic Compost", "quantity": "50kg", "method": "Spread"},
            {"name": "Urea", "quantity": "25kg", "method": "Soil Application"},
            {"name": "Phosphate", "quantity": "15kg", "method": "Drip"},
        ]
        crop_agents = [
            {"name": "Pesticide A", "quantity": "2L", "target": "Aphids"},
            {"name": "Fungicide B", "quantity": "1.5L", "target": "Rust"},
            {"name": "Herbicide C", "quantity": "3L", "target": "Weeds"},
        ]
        intercultural_activities = [
            {"type": "Weeding", "area": "50 sqm", "workers": 3},
            {"type": "Mulching", "area": "30 sqm", "workers": 2},
            {"type": "Tilling", "area": "100 sqm", "workers": 4},
        ]
        propagation_types = ["Cutting", "Grafting", "Layering", "Seeds", "Tissue Culture"]
        units = ["kg", "pcs", "liters"]

        activities_to_create = []

        # Generate dates over the past year
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=365)

        for i in range(count):
            # Random date within the past year
            random_days = random.randint(0, 365)
            activity_date = end_date - timedelta(days=random_days)

            activity_type = random.choice(activity_types)

            # Base activity data
            activity_data = {
                'farm': farm,
                'activity_type': activity_type,
                'date': activity_date,
                'remark': f'Auto-generated test data #{i+1}',
                'optional_field': f'Optional-{random.randint(1, 100)}',
            }

            # Type-specific fields
            if activity_type == "Plantation":
                activity_data.update({
                    'plant_name': random.choice(plant_names),
                    'no_of_plants': random.randint(10, 500),
                    'variety': random.choice(varieties),
                    'vendor': random.choice(vendors),
                    'external_id': f'EXT-{random.randint(1000, 9999)}',
                    'plus_code': f'+{random.randint(10, 99)}.{random.randint(10, 99)}',
                    'planted_by': random.choice(['John Doe', 'Jane Smith', 'Farm Team', 'Workers Group A']),
                })

            elif activity_type == "Harvest":
                activity_data.update({
                    'field_produce': random.choice(plant_names),
                    'quantity': round(random.uniform(50.5, 500.5), 2),
                    'unit': random.choice(units),
                    'variety': random.choice(varieties),
                })

            elif activity_type == "Nutrient Management":
                activity_data.update({
                    'nutrient': random.choice(nutrients),
                    'applied_on': random.choice(plant_names),
                })

            elif activity_type == "Crop Protection":
                activity_data.update({
                    'crop_protection_agent': random.choice(crop_agents),
                    'applied_on': random.choice(plant_names),
                })

            elif activity_type == "Watering":
                activity_data.update({
                    'area': f'{random.randint(10, 200)} sqm',
                    'variety': random.choice(plant_names),
                })

            elif activity_type == "Intercultural":
                activity_data.update({
                    'activity': random.choice(intercultural_activities),
                })

            elif activity_type == "Training and Pruning":
                activity_data.update({
                    'plant_area': f'{random.randint(20, 150)} sqm',
                    'variety': random.choice(plant_names),
                })

            elif activity_type == "Plant Propagation":
                activity_data.update({
                    'type': random.choice(propagation_types),
                    'number': random.randint(50, 1000),
                    'plant_name_propagation': random.choice(plant_names),
                    'plant_propagation_type': random.choice(propagation_types),
                })

            activities_to_create.append(Activity(**activity_data))

            # Progress indicator every 100 records
            if (i + 1) % 100 == 0:
                self.stdout.write(f'Prepared {i + 1}/{count} activities...')

        # Bulk create for better performance
        self.stdout.write(self.style.WARNING('Inserting activities into database...'))
        Activity.objects.bulk_create(activities_to_create, batch_size=100)

        self.stdout.write(self.style.SUCCESS(f'Successfully created {count} fake activities!'))
        self.stdout.write(self.style.SUCCESS(f'Date range: {start_date} to {end_date}'))
