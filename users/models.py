from django.contrib.auth.models import AbstractUser, BaseUserManager, Group, Permission
from django.db import models
from farms.models import Farm

# Define role choices as a constant to be reused across models
ROLE_CHOICES = [
    ('admin', 'Admin'),
    ('accountant', 'Accountant'),
    ('farm_owner', 'Farm Owner'),
    ('farm_manager', 'Farm Manager'),
    ('field_worker', 'Field Worker'),
    ('viewer', 'Viewer'),
]

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'admin')
        return self.create_user(email, password, **extra_fields)

class CustomUser(AbstractUser):
    username = None
    email = models.EmailField(unique=True)

    # Basic Details
    user_id = models.CharField(max_length=10, unique=True, null=True, blank=True, help_text="Alphanumeric, max 10 chars, no special chars or spaces")
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50, blank=True, null=True)
    dob = models.DateField(null=True, blank=True, help_text="Must be 18 years or older")
    gender = models.CharField(
        max_length=10,
        choices=[("male", "Male"), ("female", "Female"), ("other", "Other")],
        default="male",
        null=True,
        blank=True
    )
    profile_pic = models.ImageField(upload_to='users/profile_pics/', null=True, blank=True)

    # Address Details
    address1 = models.TextField(null=True, blank=True)
    village_town_city = models.CharField(max_length=100, null=True, blank=True)
    state = models.CharField(max_length=100, null=True, blank=True)
    country = models.CharField(max_length=100, default="India")
    of = models.CharField(max_length=255, blank=True, null=True, help_text="Optional Field")

    # Contact Details
    contact1 = models.CharField(max_length=15, unique=True)
    contact2 = models.CharField(max_length=15, null=True, blank=True)
    emergency_contact = models.CharField(max_length=15, null=True, blank=True)

    # Identification & Proof Details
    proof_type1 = models.CharField(
        max_length=30,
        choices=[
            ("uid", "UID"),
            ("pan", "PAN"),
            ("driving_license", "Driving License"),
            ("voter_id", "Voter ID"),
            ("other", "Other")
        ],
        null=True,
        blank=True
    )
    id_number1 = models.CharField(max_length=50, null=True, blank=True, help_text="Encrypted")

    proof_type2 = models.CharField(
        max_length=30,
        choices=[
            ("uid", "UID"),
            ("pan", "PAN"),
            ("driving_license", "Driving License"),
            ("voter_id", "Voter ID"),
            ("other", "Other")
        ],
        null=True,
        blank=True
    )
    id_number2 = models.CharField(max_length=50, null=True, blank=True, help_text="Encrypted")

    # Legacy fields (keeping for backward compatibility)
    address = models.TextField(null=True, blank=True)  # Deprecated - use address1
    identity_number = models.CharField(max_length=50, null=True, blank=True)  # Deprecated - use id_number1
    proof_type = models.CharField(max_length=20, null=True, blank=True)  # Deprecated - use proof_type1

    # Employment Details
    role = models.CharField(
        max_length=30,
        choices=ROLE_CHOICES,
        default='field_worker'
    )
    date_of_joining = models.DateField(null=True, blank=True, help_text="Cannot be in future")

    groups = models.ManyToManyField(Group, related_name="custom_user_groups", blank=True)
    user_permissions = models.ManyToManyField(Permission, related_name="custom_user_permissions", blank=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'contact1']

    objects = CustomUserManager()

    def __str__(self):
        return f"{self.first_name} {self.last_name or ''} ({self.email})".strip()
class Contact(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True, null=True)
    company = models.CharField(max_length=255, blank=True, null=True)
    phone1 = models.CharField(max_length=15)
    phone2 = models.CharField(max_length=15, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    address1 = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100, default="India")
    optional_field = models.TextField(blank=True, null=True)
    tags = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class AttendanceRecord(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Full-P', 'Full Present'),
        ('Half-H', 'Half Day'),
        ('A', 'Absent'),
    ]

    employee = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    farm = models.ForeignKey(Farm, on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Pending')
    location = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['employee', 'date']),
        ]
        ordering = ['-date']

    def __str__(self):
        return f"{self.employee.first_name} {self.employee.last_name} - {self.date} - {self.status}"


class UserDeactivation(models.Model):
    REASON_CHOICES = [
        ('absconded', 'Absconded'),
        ('left', 'Left'),
        ('retirement', 'Retirement'),
        ('terminated', 'Terminated'),
        ('others', 'Others'),
    ]

    HANDOVER_CHOICES = [
        ('yes', 'Yes'),
        ('no', 'No'),
    ]

    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='deactivations')
    reason = models.CharField(max_length=20, choices=REASON_CHOICES)
    last_working_day = models.DateField()
    handover = models.CharField(max_length=3, choices=HANDOVER_CHOICES)
    of = models.CharField(max_length=255, blank=True, null=True, help_text="OF field")

    # Deactivated by (admin who performed the deactivation)
    deactivated_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        related_name='users_deactivated'
    )

    deactivated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-deactivated_at']

    def __str__(self):
        return f"{self.user.first_name} {self.user.last_name} - Deactivated on {self.deactivated_at.date()}"


class RolePermission(models.Model):
    """
    Model to define granular permissions for each role.
    This allows dynamic permission management per role.
    """
    # Predefined permission categories matching the application modules
    PERMISSION_CATEGORIES = [
        ('dashboard', 'Dashboard'),
        ('daily_activity', 'Daily Activity'),
        ('inventory', 'Inventory Management'),
        ('contacts', 'Contact Management'),
        ('my_farm', 'My Farm'),
        ('farm_setup', 'Farm Setup'),
    ]

    role = models.CharField(max_length=30, choices=ROLE_CHOICES, unique=False)
    category = models.CharField(max_length=50)
    permission_name = models.CharField(max_length=100)
    can_view = models.BooleanField(default=False)
    can_create = models.BooleanField(default=False)
    can_edit = models.BooleanField(default=False)
    can_delete = models.BooleanField(default=False)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['role', 'category', 'permission_name']
        ordering = ['role', 'category', 'permission_name']

    def __str__(self):
        return f"{self.role} - {self.category}: {self.permission_name}"
