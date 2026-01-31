from django.db import models

from farms.models import Farm

class InventoryItem(models.Model):
    INVENTORY_TYPE_CHOICES = [
        ('non_consumable', 'Non-Consumable'),
        ('consumable', 'Consumable'),
    ]

    STATUS_CHOICES = [
        ('in_use', 'In Use'),
        ('loaned_out', 'Loaned Out'),
        ('maintenance', 'Maintenance'),
        ('out_of_service', 'Out of Service'),
    ]

    PURCHASE_TYPE_CHOICES = [
        ('lease', 'Lease'),
        ('purchase', 'Purchase'),
    ]

    TRANSFER_TYPE_CHOICES = [
        ('transfer', 'Transfer'),
        ('purchase', 'Purchase'),
    ]

    SIZE_CHOICES = [
        ("S", "Small"),
        ("M", "Medium"),
        ("L", "Large"),
    ]

    # Category choices for Consumables
    CATEGORY_CHOICES = [
        ('plant_propagation', 'Plant Propagation'),
        ('organic', 'Organic'),
        ('chemical', 'Chemical'),
        ('crop_protection', 'Crop Protection Items'),
        ('pgr_hormonal', 'PGR (PlantGrowthRegulator) Hormonal'),
        ('livestock', 'Livestock'),
        ('miscellaneous', 'Miscellaneous'),
    ]

    # Subcategory choices
    PLANT_PROPAGATION_CHOICES = [
        ('seed', 'Seed'),
        ('seedling', 'Seedling'),
        ('plant', 'Plant'),
    ]

    ORGANIC_CHOICES = [
        ('cocopeat', 'Cocopeat'),
        ('cow_dung', 'Cow Dung'),
        ('humic_substance', 'Humic Substance'),
        ('mustard_cake', 'Mustard Cake'),
        ('neem_cake', 'Neem Cake'),
        ('vermicompost', 'Vermicompost'),
        ('others', 'Others'),
    ]

    CHEMICAL_CHOICES = [
        ('micro', 'Micro'),
        ('macro_npk', 'Macro(NPK)'),
        ('others', 'Others'),
    ]

    CROP_PROTECTION_CHOICES = [
        ('fungicide', 'Fungicide'),
        ('herbicide', 'Herbicide'),
        ('insecticide', 'Insecticide'),
        ('other_pesticides', 'Other Pesticides'),
    ]

    PGR_HORMONAL_CHOICES = [
        ('root_inducer', 'Root Inducer'),
        ('flower_inducer', 'Flower Inducer'),
        ('fruit_growth_regulator', 'Fruit Growth Regulator'),
        ('others', 'Others'),
    ]

    LIVESTOCK_CHOICES = [
        ('paddy_straw', 'Paddy Straw'),
        ('ricebran', 'Ricebran'),
        ('vaccination', 'Vaccination'),
        ('others', 'Others'),
    ]

    MISCELLANEOUS_CHOICES = [
        ('fuel', 'Fuel'),
        ('lime', 'Lime'),
        ('poly_bag', 'Poly Bag'),
        ('sand', 'Sand'),
        ('seedling_tray', 'Seedling Tray'),
        ('shade_net_greenhouse_cover', 'Shade net/Greenhouse cover'),
        ('soil', 'Soil'),
        ('others', 'Others'),
    ]

    TYPE_CHOICES = [
        ('farm', 'Farm'),
        ('non_farm', 'Non Farm'),
    ]

    SERVICE_FREQUENCY_CHOICES = [
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('annually', 'Annually'),
        ('hours_of_usage', 'Hours of Usage'),
    ]

    # Common Fields
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name="inventory_items")
    name = models.CharField(max_length=255)
    inventory_type = models.CharField(max_length=20, choices=INVENTORY_TYPE_CHOICES)
    sku_id = models.CharField(max_length=100, unique=True)
    date_acquired = models.DateField()
    remark = models.TextField(blank=True, null=True)
    bill_file = models.FileField(upload_to='inventory/bills/', blank=True, null=True)

    # Consumable Fields
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, blank=True, null=True)
    subcategory = models.CharField(max_length=50, blank=True, null=True)
    brand = models.CharField(max_length=255, blank=True, null=True)
    attribute = models.CharField(max_length=255, blank=True, null=True)
    unit = models.CharField(max_length=50, blank=True, null=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=3, blank=True, null=True)
    expiry_date = models.DateField(blank=True, null=True)
    of = models.CharField(max_length=255, blank=True, null=True)
    variety = models.CharField(max_length=255, blank=True, null=True)
    size = models.CharField(max_length=1, choices=SIZE_CHOICES, blank=True, null=True)
    transfer_or_purchase = models.CharField(max_length=10, choices=TRANSFER_TYPE_CHOICES, blank=True, null=True)
    purchased_from = models.CharField(max_length=255, blank=True, null=True)
    alert_when_less_than = models.PositiveIntegerField(blank=True, null=True)

    # Non-Consumable Fields
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, blank=True, null=True)
    brand_model = models.CharField(max_length=255, blank=True, null=True)
    attribute_non_consumable = models.CharField(max_length=255, blank=True, null=True)
    serial_number = models.CharField(max_length=100, unique=True, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, blank=True, null=True)
    service_frequency = models.CharField(max_length=20, choices=SERVICE_FREQUENCY_CHOICES, blank=True, null=True)
    warranty_amc_valid_upto = models.DateField(blank=True, null=True)
    last_service_date = models.DateField(blank=True, null=True)
    next_service_due = models.DateField(blank=True, null=True)
    of_non_consumable = models.CharField(max_length=255, blank=True, null=True)
    lease_or_purchase = models.CharField(max_length=10, choices=PURCHASE_TYPE_CHOICES, blank=True, null=True)

    def __str__(self):
        return f"{self.name} ({self.inventory_type})"
