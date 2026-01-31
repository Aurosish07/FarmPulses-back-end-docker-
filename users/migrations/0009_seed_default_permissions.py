# Generated data migration for seeding default role permissions

from django.db import migrations


def seed_default_permissions(apps, schema_editor):
    """
    Seed default permissions for all roles based on the specification.
    """
    RolePermission = apps.get_model('users', 'RolePermission')

    # Default permission structure based on specification
    # Modules: Dashboard, Daily Activity, Inventory Management, Contact Management, My Farm, Farm Setup
    default_permissions = {
        'admin': {
            'dashboard': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True},
            'daily_activity': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True},
            'inventory': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True},
            'contacts': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True},
            'my_farm': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True},
            'farm_setup': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True},
        },
        'accountant': {
            'dashboard': {'can_view': True, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'daily_activity': {'can_view': True, 'can_create': True, 'can_edit': False, 'can_delete': False},  # Only Transaction
            'inventory': {'can_view': False, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'contacts': {'can_view': False, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'my_farm': {'can_view': True, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'farm_setup': {'can_view': False, 'can_create': False, 'can_edit': False, 'can_delete': False},
        },
        'farm_owner': {
            'dashboard': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True},
            'daily_activity': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True},
            'inventory': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True},
            'contacts': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True},
            'my_farm': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True},
            'farm_setup': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True},
        },
        'farm_manager': {
            'dashboard': {'can_view': True, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'daily_activity': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': False},
            'inventory': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': False},
            'contacts': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': False},
            'my_farm': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': False},
            'farm_setup': {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': False},
        },
        'field_worker': {
            'dashboard': {'can_view': True, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'daily_activity': {'can_view': True, 'can_create': True, 'can_edit': False, 'can_delete': False},  # Attendance for self only
            'inventory': {'can_view': False, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'contacts': {'can_view': False, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'my_farm': {'can_view': True, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'farm_setup': {'can_view': False, 'can_create': False, 'can_edit': False, 'can_delete': False},
        },
        'viewer': {
            'dashboard': {'can_view': True, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'daily_activity': {'can_view': False, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'inventory': {'can_view': False, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'contacts': {'can_view': False, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'my_farm': {'can_view': True, 'can_create': False, 'can_edit': False, 'can_delete': False},
            'farm_setup': {'can_view': False, 'can_create': False, 'can_edit': False, 'can_delete': False},
        }
    }

    # Create permissions for each role and category
    for role, categories in default_permissions.items():
        for category, perms in categories.items():
            # Check if permission already exists
            existing_perm = RolePermission.objects.filter(
                role=role,
                category=category,
                permission_name=category
            ).first()

            if not existing_perm:
                RolePermission.objects.create(
                    role=role,
                    category=category,
                    permission_name=category,
                    can_view=perms['can_view'],
                    can_create=perms['can_create'],
                    can_edit=perms['can_edit'],
                    can_delete=perms['can_delete'],
                    description=f"Default {category} permissions for {role}"
                )


def reverse_seed(apps, schema_editor):
    """
    Remove all seeded permissions if migration is reversed.
    """
    RolePermission = apps.get_model('users', 'RolePermission')
    RolePermission.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0008_rolepermission'),  # Fixed: RolePermission is created in migration 0008
    ]

    operations = [
        migrations.RunPython(seed_default_permissions, reverse_seed),
    ]
