from django.urls import path

from .views import (
    contact_detail, contacts_list_create, create_user, delete_user,
    LoginView, update_user, user_detail, verify_token, current_user,
    list_users, deactivate_user, user_deactivation_details, reactivate_user,
    # Role Permissions
    list_role_permissions, get_role_permissions_by_role, create_role_permission,
    update_role_permission, delete_role_permission, bulk_update_role_permissions,
    get_user_permissions, initialize_default_permissions,
)

urlpatterns = [
    path('login/', LoginView.as_view(), name='login'),
    path('verify/', verify_token, name='verify-token'),
    path('users/me/', current_user, name='current_user'),
    path('users/', list_users, name='list_users'),
    path("contacts/", contacts_list_create, name="contacts_list_create"),
    path("contacts/<int:pk>/", contact_detail, name="contact_detail"),
    path('create-user/', create_user, name='create_user'),
    path('users/<int:pk>/update/', update_user, name='update_user'),
    path('users/<int:pk>/delete/', delete_user, name='delete_user'),
    path('users/<int:pk>/deactivate/', deactivate_user, name='deactivate_user'),
    path('users/<int:pk>/reactivate/', reactivate_user, name='reactivate_user'),
    path('users/<int:pk>/deactivation-details/', user_deactivation_details, name='user_deactivation_details'),
    path('users/<int:pk>/', user_detail, name='user_detail'),

    # Role Permissions URLs
    path('permissions/', list_role_permissions, name='list_role_permissions'),
    path('permissions/role/<str:role>/', get_role_permissions_by_role, name='get_role_permissions_by_role'),
    path('permissions/create/', create_role_permission, name='create_role_permission'),
    path('permissions/<int:pk>/update/', update_role_permission, name='update_role_permission'),
    path('permissions/<int:pk>/delete/', delete_role_permission, name='delete_role_permission'),
    path('permissions/bulk-update/', bulk_update_role_permissions, name='bulk_update_role_permissions'),
    path('permissions/user/', get_user_permissions, name='get_user_permissions'),
    path('permissions/initialize/', initialize_default_permissions, name='initialize_default_permissions'),
]