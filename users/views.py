from rest_framework.decorators import api_view, permission_classes  # type: ignore
from rest_framework.permissions import AllowAny, IsAuthenticated  # type: ignore
from rest_framework.response import Response  # type: ignore
from rest_framework import status  # type: ignore
from rest_framework_simplejwt.tokens import RefreshToken  # type: ignore
from rest_framework.pagination import PageNumberPagination
from .models import CustomUser, Contact, UserDeactivation, RolePermission


class ContactPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100
from .serializers import ContactSerializer, RolePermissionSerializer
from farms.models import FarmUser
from django.db.models import Q
from django.db.models import Count
from django.core.exceptions import ValidationError
from datetime import datetime
from .validators import (
    validate_user_id,
    validate_age_18_plus,
    validate_doj_not_future,
    validate_password_strength,
    validate_pan_number,
    validate_uid_number,
    validate_voter_id,
    validate_phone_number
)
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.views import APIView


@method_decorator(csrf_exempt, name='dispatch')
class LoginView(APIView):
    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")

        if not email or not password:
            return Response({"error": "Email and password are required"}, status=status.HTTP_400_BAD_REQUEST)

        email = email.lower()
        user = CustomUser.objects.filter(email=email).first()

        if not user:
            return Response({"error": "User with this email does not exist"}, status=status.HTTP_404_NOT_FOUND)

        if not user.check_password(password):
            return Response({"error": "Incorrect password"}, status=status.HTTP_401_UNAUTHORIZED)

        # Check if user is deactivated
        if not user.is_active:
            return Response({
                "error": "Your account has been deactivated. Please contact your administrator for assistance."
            }, status=status.HTTP_403_FORBIDDEN)

        refresh = RefreshToken.for_user(user)
        
        # Prepare full user details
        user_data = {
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "dob": user.dob.isoformat() if user.dob else None,
            "gender": user.gender,
            "address": user.address,
            "identity_number": user.identity_number,
            "proof_type": user.proof_type,
            "contact1": user.contact1,
            "contact2": user.contact2,
            "emergency_contact": user.emergency_contact,
            "role": user.role,
            "date_of_joining": user.date_of_joining.isoformat() if user.date_of_joining else None,
            "date_joined": user.date_joined.isoformat() if user.date_joined else None,
            "is_active": user.is_active,
            "is_staff": user.is_staff,
            "is_superuser": user.is_superuser,
        }
        
        # Prepare base response data
        response_data = {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "role": user.role,
            "user": user_data  # Full user details here
        }

        # Check if user is not admin and get farm assignments
        if user.role != 'admin':
            try:
                from farms.models import FarmUser
                
                farm_users = FarmUser.objects.filter(user=user).select_related('farm')
                
                if farm_users.exists():
                    farms = []
                    for farm_user in farm_users:
                        farm_data = {
                            "id": farm_user.farm.id,
                            "name": farm_user.farm.name,
                            "user_role": getattr(farm_user, 'role', 'employee'),
                            "farm_user_id": farm_user.id,
                            "is_active": getattr(farm_user.farm, 'is_active', True),
                        }
                        
                        # Add optional farm fields if they exist
                        optional_fields = ['location', 'plus_code', 'description', 'area', 'crop_type']
                        for field in optional_fields:
                            if hasattr(farm_user.farm, field):
                                farm_data[field] = getattr(farm_user.farm, field, '')
                        
                        farms.append(farm_data)
                    
                    response_data["farms"] = farms
                    response_data["total_farms"] = len(farms)
                    
                    # Set default farm if only one exists
                    if len(farms) == 1:
                        response_data["default_farm_id"] = farms[0]["id"]
                        
                else:
                    response_data["farms"] = []
                    response_data["total_farms"] = 0
                    response_data["message"] = "No farms assigned to this user. Please contact your administrator."
                    
            except Exception as e:
                # Handle any import or database errors gracefully
                response_data["farms"] = []
                response_data["error"] = "Unable to fetch farm assignments"
                print(f"Error fetching farms for user {user.id}: {str(e)}")

        else:
            # For admin users, you might want to return all farms or none
            response_data["is_admin"] = True

        return Response(response_data, status=status.HTTP_200_OK)

@api_view(["POST"])
@permission_classes([AllowAny])
def create_user(request):
    """API to create a new user (admin only) with all fields."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to create users."}, status=status.HTTP_403_FORBIDDEN)

    # Required fields
    required_fields = [
        "first_name", "gender", "dob", "role", "contact1",
        "address1", "village_town_city", "state", "country",
        "date_of_joining", "password"
    ]

    data = request.data

    # Check required fields
    for field in required_fields:
        if not data.get(field):
            return Response({"error": f"{field} is required"}, status=status.HTTP_400_BAD_REQUEST)

    # Extract and sanitize fields
    user_id = data.get("user_id", "").strip() if data.get("user_id") else None
    email = data.get("email", "").strip().lower() if data.get("email") else None
    password = data.get("password", "").strip()
    first_name = data.get("first_name", "").strip()
    last_name = data.get("last_name", "").strip() if data.get("last_name") else None
    gender = data.get("gender", "").strip()
    address1 = data.get("address1", "").strip()
    village_town_city = data.get("village_town_city", "").strip()
    state = data.get("state", "").strip()
    country = data.get("country", "India").strip()
    of = data.get("of", "").strip() if data.get("of") else None
    contact1 = data.get("contact1", "").strip()
    contact2 = data.get("contact2", "").strip() if data.get("contact2") else None
    emergency_contact = data.get("emergency_contact", "").strip() if data.get("emergency_contact") else None
    role = data.get("role", "field_worker").strip()
    proof_type1 = data.get("proof_type1", "").strip() if data.get("proof_type1") else None
    id_number1 = data.get("id_number1", "").strip() if data.get("id_number1") else None
    proof_type2 = data.get("proof_type2", "").strip() if data.get("proof_type2") else None
    id_number2 = data.get("id_number2", "").strip() if data.get("id_number2") else None

    # Handle date fields
    dob_str = data.get("dob")
    date_of_joining_str = data.get("date_of_joining")

    try:
        # Parse dates
        if isinstance(dob_str, str):
            dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
        else:
            dob = dob_str

        if isinstance(date_of_joining_str, str):
            date_of_joining = datetime.strptime(date_of_joining_str, "%Y-%m-%d").date()
        else:
            date_of_joining = date_of_joining_str
    except ValueError as e:
        return Response({"error": f"Invalid date format: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    # Validate user_id format
    if user_id:
        try:
            validate_user_id(user_id)
        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        # Check for unique user_id
        if CustomUser.objects.filter(user_id=user_id).exists():
            return Response({"error": f"User ID '{user_id}' already exists"}, status=status.HTTP_400_BAD_REQUEST)

    # Validate DOB (18+ years)
    try:
        validate_age_18_plus(dob)
    except ValidationError as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    # Validate date of joining (not in future)
    try:
        validate_doj_not_future(date_of_joining)
    except ValidationError as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    # Validate password strength
    try:
        validate_password_strength(password)
    except ValidationError as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    # Validate contact numbers
    try:
        validate_phone_number(contact1)
        if contact2:
            validate_phone_number(contact2)
    except ValidationError as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    # Validate proof type 1 and id_number1
    if proof_type1 and id_number1:
        try:
            if proof_type1.lower() == "pan":
                validate_pan_number(id_number1)
            elif proof_type1.lower() == "uid":
                validate_uid_number(id_number1)
            elif proof_type1.lower() == "voter_id":
                validate_voter_id(id_number1)
        except ValidationError as e:
            return Response({"error": f"Invalid proof_type1 {proof_type1}: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    # Validate proof type 2 and id_number2
    if proof_type2 and id_number2:
        try:
            if proof_type2.lower() == "pan":
                validate_pan_number(id_number2)
            elif proof_type2.lower() == "uid":
                validate_uid_number(id_number2)
            elif proof_type2.lower() == "voter_id":
                validate_voter_id(id_number2)
        except ValidationError as e:
            return Response({"error": f"Invalid proof_type2 {proof_type2}: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    # Check for unique email if provided
    if email and CustomUser.objects.filter(email=email).exists():
        return Response({"error": "User with this email already exists"}, status=status.HTTP_400_BAD_REQUEST)

    # Check for unique contact1
    if CustomUser.objects.filter(contact1=contact1).exists():
        return Response({"error": "User with this contact number already exists"}, status=status.HTTP_400_BAD_REQUEST)

    # Validate role choices
    valid_roles = ['admin', 'accountant', 'farm_owner', 'farm_manager', 'field_worker', 'viewer']
    if role not in valid_roles:
        return Response({"error": f"Invalid role. Must be one of: {', '.join(valid_roles)}"}, status=status.HTTP_400_BAD_REQUEST)

    # Handle profile_pic file upload
    profile_pic = request.FILES.get('profile_pic', None)

    # Create the user
    try:
        user = CustomUser.objects.create_user(
            email=email or f"{user_id}@farmapp.local" if user_id else f"{contact1}@farmapp.local",
            password=password,
            user_id=user_id,
            first_name=first_name,
            last_name=last_name,
            dob=dob,
            gender=gender,
            address1=address1,
            village_town_city=village_town_city,
            state=state,
            country=country,
            of=of,
            contact1=contact1,
            contact2=contact2,
            emergency_contact=emergency_contact,
            role=role,
            date_of_joining=date_of_joining,
            proof_type1=proof_type1,
            id_number1=id_number1,
            proof_type2=proof_type2,
            id_number2=id_number2,
            profile_pic=profile_pic,
        )
    except Exception as e:
        return Response({"error": f"Failed to create user: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    # Log user creation details for debugging
    print(f"User created with user_id: {user_id or 'N/A'}, email: {email or 'N/A'}, contact1: {contact1}")

    # Build response with user identifier
    user_identifier = user_id or email or contact1

    return Response(
        {
            "message": f"User {user_identifier} has been created successfully.",
            "user": {
                "id": user.id,
                "user_id": user.user_id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "name": f"{user.first_name} {user.last_name or ''}".strip(),
                "dob": user.dob,
                "gender": user.gender,
                "address1": user.address1,
                "village_town_city": user.village_town_city,
                "state": user.state,
                "country": user.country,
                "of": user.of,
                "contact1": user.contact1,
                "contact2": user.contact2,
                "emergency_contact": user.emergency_contact,
                "role": user.role,
                "date_of_joining": user.date_of_joining,
                "proof_type1": user.proof_type1,
                "id_number1": user.id_number1,
                "proof_type2": user.proof_type2,
                "id_number2": user.id_number2,
                "profile_pic": user.profile_pic.url if user.profile_pic else None,
            },
        },
        status=status.HTTP_201_CREATED,
    )

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def verify_token(request):
    # Check if user is active
    if not request.user.is_active:
        return Response({
            "error": "Your account has been deactivated. Please contact your administrator."
        }, status=status.HTTP_403_FORBIDDEN)

    return Response({
        "message": "Token is valid",
        "user": {
            "id": request.user.id,
            "email": request.user.email,
            "is_active": request.user.is_active
        }
    }, status=status.HTTP_200_OK)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def current_user(request):
    user = request.user

    # Check if user is active
    if not user.is_active:
        return Response({
            "error": "Your account has been deactivated. Please contact your administrator."
        }, status=status.HTTP_403_FORBIDDEN)

    return Response(
        {
            "id": user.id,
            "name": f"{user.first_name} {user.last_name}".strip() or None,
            "email": user.email,
            "dob": user.dob,
            "gender": user.gender,
            "address": user.address,
            "identity_number": user.identity_number,
            "proof_type": user.proof_type,
            "contact1": user.contact1,
            "contact2": user.contact2,
            "emergency_contact": user.emergency_contact,
            "role": user.role,
            "date_of_joining": user.date_of_joining,
            "is_active": user.is_active,
        },
        status=status.HTTP_200_OK,
    )

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_users(request):
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to view users."}, status=status.HTTP_403_FORBIDDEN)

    # Get pagination parameters
    page = request.GET.get('page', None)
    page_size = request.GET.get('page_size', None)

    users = CustomUser.objects.all().values(
        "id", "user_id", "email", "first_name", "last_name", "dob", "gender", "address",
        "identity_number", "proof_type", "contact1", "contact2",
        "emergency_contact", "role", "date_of_joining", "is_active"
    )

    # If pagination parameters are provided, use pagination
    if page and page_size:
        paginator = ContactPagination()
        paginator.page_size = int(page_size)
        paginated_users = paginator.paginate_queryset(users, request)
        if paginated_users is not None:
            return paginator.get_paginated_response(list(paginated_users))

    # Otherwise return all users (backward compatibility)
    return Response({"users": list(users)}, status=status.HTTP_200_OK)

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def contacts_list_create(request):
    if request.method == "GET":
        # --- Parameters ---
        search_query = request.GET.get("search", "")
        sort_by = request.GET.get("sort_by", "first_name")  # Updated default sort field
        order = request.GET.get("order", "asc").lower()

        # Filter parameters - updated to match new model fields
        filter_tags_str = request.GET.get("tags", "")
        filter_city = request.GET.get("city", "")
        filter_state = request.GET.get("state", "")
        filter_country = request.GET.get("country", "")
        filter_company = request.GET.get("company", "")

        # --- Base Queryset ---
        contacts = Contact.objects.all()

        # --- Apply Search ---
        if search_query:
            contacts = contacts.filter(
                Q(first_name__icontains=search_query) |
                Q(last_name__icontains=search_query) |
                Q(company__icontains=search_query) |
                Q(email__icontains=search_query) |
                Q(phone1__icontains=search_query) |
                Q(phone2__icontains=search_query) |
                Q(address1__icontains=search_query) |
                Q(address2__icontains=search_query) |
                Q(address3__icontains=search_query) |
                Q(city__icontains=search_query) |
                Q(state__icontains=search_query) |
                Q(country__icontains=search_query) |
                Q(optional_field__icontains=search_query) |
                Q(tags__icontains=search_query)
            )

        # --- Apply Specific Filters ---
        if filter_city:
            contacts = contacts.filter(city__icontains=filter_city)
        if filter_state:
            contacts = contacts.filter(state__icontains=filter_state)
        if filter_country:
            contacts = contacts.filter(country__icontains=filter_country)
        if filter_company:
            contacts = contacts.filter(company__icontains=filter_company)

        # Apply Tags Filter
        if filter_tags_str:
            tags_list = [tag.strip() for tag in filter_tags_str.split(',') if tag.strip()]
            if tags_list:
                tags_query = Q()
                for tag in tags_list:
                    tags_query |= Q(tags__icontains=tag)
                contacts = contacts.filter(tags_query)

        # --- Apply Sorting ---
        # Updated valid sort fields to match new model
        valid_sort_fields = [
            'first_name', 'last_name', 'company', 'phone1', 'phone2', 
            'email', 'city', 'state', 'country', 'created_at', 'updated_at'
        ]
        if sort_by not in valid_sort_fields and sort_by.lstrip('-') not in valid_sort_fields:
            sort_by = "first_name"  # Default to first_name

        if order == "desc":
            sort_by = f"-{sort_by}"

        contacts = contacts.order_by(sort_by)

        # --- Apply Pagination ---
        paginator = ContactPagination()
        page = paginator.paginate_queryset(contacts, request)
        if page is not None:
            serializer = ContactSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)

        # Fallback if pagination is disabled
        serializer = ContactSerializer(contacts, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    elif request.method == "POST":
        if not request.user.is_authenticated:
            return Response({"error": "Authentication required."}, status=status.HTTP_401_UNAUTHORIZED)

        # Validate required fields based on new model structure
        required_fields = ["first_name", "phone1", "address1", "city", "state"]
        data = request.data
        
        for field in required_fields:
            if not data.get(field):
                return Response({"error": f"{field} is required"}, status=status.HTTP_400_BAD_REQUEST)

        serializer = ContactSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        else:
            print(f"Contact creation failed with errors: {serializer.errors}")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(["GET", "PUT", "DELETE"])
@permission_classes([IsAuthenticated])
def contact_detail(request, pk):
    try:
        contact = Contact.objects.get(pk=pk)
    except Contact.DoesNotExist:
        return Response({"error": "Contact not found"}, status=status.HTTP_404_NOT_FOUND)

    if request.method == "GET":
        serializer = ContactSerializer(contact)
        return Response(serializer.data)

    elif request.method == "PUT":
        data = request.data
        
        # Validate required fields for updates
        required_fields = ["first_name", "last_name", "phone1", "address1", "city", "state"]
        for field in required_fields:
            if field in data and not data.get(field):
                return Response({"error": f"{field} cannot be empty"}, status=status.HTTP_400_BAD_REQUEST)

        # Check for unique phone1 constraint (excluding current contact)
        phone1 = data.get("phone1")
        if phone1 and Contact.objects.filter(phone1=phone1).exclude(pk=pk).exists():
            return Response({"error": "Contact with this phone number already exists"}, status=status.HTTP_400_BAD_REQUEST)

        # Check for unique email if provided (excluding current contact)
        email = data.get("email")
        if email and Contact.objects.filter(email=email).exclude(pk=pk).exists():
            return Response({"error": "Contact with this email already exists"}, status=status.HTTP_400_BAD_REQUEST)

        serializer = ContactSerializer(contact, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        else:
            print(f"Contact update failed with errors: {serializer.errors}")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == "DELETE":
        contact.delete()
        return Response({"message": "Contact deleted successfully"}, status=status.HTTP_204_NO_CONTENT)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def contact_search_suggestions(request):
    """Get search suggestions for contacts based on query"""
    query = request.GET.get("q", "").strip()
    
    if not query or len(query) < 2:
        return Response({"suggestions": []}, status=status.HTTP_200_OK)
    
    contacts = Contact.objects.filter(
        Q(first_name__icontains=query) |
        Q(last_name__icontains=query) |
        Q(company__icontains=query) |
        Q(phone1__icontains=query)
    )[:10]  # Limit to 10 suggestions
    
    suggestions = []
    for contact in contacts:
        suggestions.append({
            "id": contact.id,
            "name": f"{contact.first_name} {contact.last_name}",
            "company": contact.company,
            "phone1": contact.phone1,
            "email": contact.email
        })
    
    return Response({"suggestions": suggestions}, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def contact_stats(request):
    """Get contact statistics"""
    total_contacts = Contact.objects.count()
    contacts_with_email = Contact.objects.filter(email__isnull=False, email__gt='').count()
    contacts_with_company = Contact.objects.filter(company__isnull=False, company__gt='').count()
    
    # Get top states
    top_states = Contact.objects.values('state').annotate(
        count=Count('state')
    ).order_by('-count')[:5]
    
    # Get top cities
    top_cities = Contact.objects.values('city').annotate(
        count=Count('city')
    ).order_by('-count')[:5]
    
    return Response({
        "total_contacts": total_contacts,
        "contacts_with_email": contacts_with_email,
        "contacts_with_company": contacts_with_company,
        "top_states": list(top_states),
        "top_cities": list(top_cities)
    }, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def contact_export(request):
    """Export contacts data"""
    contacts = Contact.objects.all().order_by('first_name', 'last_name')
    
    export_data = []
    for contact in contacts:
        export_data.append({
            "first_name": contact.first_name,
            "last_name": contact.last_name,
            "company": contact.company or "",
            "phone1": contact.phone1,
            "phone2": contact.phone2 or "",
            "email": contact.email or "",
            "address1": contact.address1,
            "address2": contact.address2 or "",
            "address3": contact.address3 or "",
            "city": contact.city,
            "state": contact.state,
            "country": contact.country,
            "optional_field": contact.optional_field or "",
            "tags": ", ".join(contact.tags) if contact.tags else "",
            "created_at": contact.created_at.isoformat(),
            "updated_at": contact.updated_at.isoformat()
        })
    
    return Response({
        "contacts": export_data,
        "total": len(export_data)
    }, status=status.HTTP_200_OK)


@api_view(["PUT"])
@permission_classes([IsAuthenticated])
def update_user(request, pk):
    """API to update an existing user (admin only)."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to update users."}, status=status.HTTP_403_FORBIDDEN)

    try:
        user = CustomUser.objects.get(pk=pk)
    except CustomUser.DoesNotExist:
        return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

    data = request.data

    # Extract fields from request (only update if provided)
    user_id = data.get("user_id", "").strip() if data.get("user_id") else None
    email = data.get("email", "").strip().lower() if data.get("email") else None
    password = data.get("password", "").strip() if data.get("password") else None
    first_name = data.get("first_name", "").strip() if data.get("first_name") else None
    last_name = data.get("last_name", "").strip() if data.get("last_name") else None
    gender = data.get("gender", "").strip() if data.get("gender") else None
    address1 = data.get("address1", "").strip() if data.get("address1") else None
    village_town_city = data.get("village_town_city", "").strip() if data.get("village_town_city") else None
    state = data.get("state", "").strip() if data.get("state") else None
    country = data.get("country", "").strip() if data.get("country") else None
    of = data.get("of", "").strip() if data.get("of") else None
    contact1 = data.get("contact1", "").strip() if data.get("contact1") else None
    contact2 = data.get("contact2", "").strip() if data.get("contact2") else None
    emergency_contact = data.get("emergency_contact", "").strip() if data.get("emergency_contact") else None
    role = data.get("role", "").strip() if data.get("role") else None
    proof_type1 = data.get("proof_type1", "").strip() if data.get("proof_type1") else None
    id_number1 = data.get("id_number1", "").strip() if data.get("id_number1") else None
    proof_type2 = data.get("proof_type2", "").strip() if data.get("proof_type2") else None
    id_number2 = data.get("id_number2", "").strip() if data.get("id_number2") else None

    # Handle date fields
    dob_str = data.get("dob")
    date_of_joining_str = data.get("date_of_joining")

    dob = None
    date_of_joining = None

    try:
        # Parse dates if provided
        if dob_str:
            if isinstance(dob_str, str):
                dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
            else:
                dob = dob_str

        if date_of_joining_str:
            if isinstance(date_of_joining_str, str):
                date_of_joining = datetime.strptime(date_of_joining_str, "%Y-%m-%d").date()
            else:
                date_of_joining = date_of_joining_str
    except ValueError as e:
        return Response({"error": f"Invalid date format: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    # Validate user_id format if provided and different from current
    if user_id and user_id != user.user_id:
        try:
            validate_user_id(user_id)
        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        # Check for unique user_id
        if CustomUser.objects.filter(user_id=user_id).exclude(pk=pk).exists():
            return Response({"error": "User with this user_id already exists"}, status=status.HTTP_400_BAD_REQUEST)

    # Validate DOB (18+ years) if provided
    if dob:
        try:
            validate_age_18_plus(dob)
        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    # Validate date of joining (not in future) if provided
    if date_of_joining:
        try:
            validate_doj_not_future(date_of_joining)
        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    # Validate password strength if provided
    if password:
        try:
            validate_password_strength(password)
        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    # Validate contact numbers if provided
    if contact1:
        try:
            validate_phone_number(contact1)
        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        # Check for unique contact1 (excluding current user)
        if CustomUser.objects.filter(contact1=contact1).exclude(pk=pk).exists():
            return Response({"error": "User with this contact number already exists"}, status=status.HTTP_400_BAD_REQUEST)

    if contact2:
        try:
            validate_phone_number(contact2)
        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    # Validate proof type 1 and id_number1 if provided
    if proof_type1 and id_number1:
        try:
            if proof_type1.lower() == "pan":
                validate_pan_number(id_number1)
            elif proof_type1.lower() == "uid":
                validate_uid_number(id_number1)
            elif proof_type1.lower() == "voter_id":
                validate_voter_id(id_number1)
        except ValidationError as e:
            return Response({"error": f"Invalid proof_type1 {proof_type1}: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    # Validate proof type 2 and id_number2 if provided
    if proof_type2 and id_number2:
        try:
            if proof_type2.lower() == "pan":
                validate_pan_number(id_number2)
            elif proof_type2.lower() == "uid":
                validate_uid_number(id_number2)
            elif proof_type2.lower() == "voter_id":
                validate_voter_id(id_number2)
        except ValidationError as e:
            return Response({"error": f"Invalid proof_type2 {proof_type2}: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    # Check for unique email if provided (excluding current user)
    if email and email != user.email:
        if CustomUser.objects.filter(email=email).exclude(pk=pk).exists():
            return Response({"error": "User with this email already exists"}, status=status.HTTP_400_BAD_REQUEST)

    # Validate role choices if provided
    if role:
        valid_roles = ['admin', 'accountant', 'farm_owner', 'farm_manager', 'field_worker', 'viewer']
        if role not in valid_roles:
            return Response({"error": f"Invalid role. Must be one of: {', '.join(valid_roles)}"}, status=status.HTTP_400_BAD_REQUEST)

    # Handle profile_pic file upload
    profile_pic = request.FILES.get('profile_pic', None)

    # Update user fields (only if provided)
    if user_id is not None:
        user.user_id = user_id
    if email is not None:
        user.email = email
    if password is not None:
        user.set_password(password)
    if first_name is not None:
        user.first_name = first_name
    if last_name is not None:
        user.last_name = last_name
    if dob is not None:
        user.dob = dob
    if gender is not None:
        user.gender = gender
    if address1 is not None:
        user.address1 = address1
    if village_town_city is not None:
        user.village_town_city = village_town_city
    if state is not None:
        user.state = state
    if country is not None:
        user.country = country
    if of is not None:
        user.of = of
    if contact1 is not None:
        user.contact1 = contact1
    if contact2 is not None:
        user.contact2 = contact2
    if emergency_contact is not None:
        user.emergency_contact = emergency_contact
    if role is not None:
        user.role = role
    if date_of_joining is not None:
        user.date_of_joining = date_of_joining
    if proof_type1 is not None:
        user.proof_type1 = proof_type1
    if id_number1 is not None:
        user.id_number1 = id_number1
    if proof_type2 is not None:
        user.proof_type2 = proof_type2
    if id_number2 is not None:
        user.id_number2 = id_number2
    if profile_pic is not None:
        user.profile_pic = profile_pic

    try:
        user.save()
    except Exception as e:
        return Response({"error": f"Failed to update user: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    # Log user update details for debugging
    print(f"User updated: user_id: {user.user_id or 'N/A'}, email: {user.email or 'N/A'}, contact1: {user.contact1}")

    # Build response with user identifier
    user_identifier = user.user_id or user.email or user.contact1

    return Response(
        {
            "message": f"User {user_identifier} has been updated successfully.",
            "user": {
                "id": user.id,
                "user_id": user.user_id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "name": f"{user.first_name} {user.last_name or ''}".strip(),
                "dob": user.dob,
                "gender": user.gender,
                "address1": user.address1,
                "village_town_city": user.village_town_city,
                "state": user.state,
                "country": user.country,
                "of": user.of,
                "contact1": user.contact1,
                "contact2": user.contact2,
                "emergency_contact": user.emergency_contact,
                "role": user.role,
                "date_of_joining": user.date_of_joining,
                "proof_type1": user.proof_type1,
                "id_number1": user.id_number1,
                "proof_type2": user.proof_type2,
                "id_number2": user.id_number2,
                "profile_pic": user.profile_pic.url if user.profile_pic else None,
            },
        },
        status=status.HTTP_200_OK,
    )


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def delete_user(request, pk):
    """API to delete an existing user (admin only)."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to delete users."}, status=status.HTTP_403_FORBIDDEN)

    try:
        user = CustomUser.objects.get(pk=pk)
    except CustomUser.DoesNotExist:
        return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

    user.delete()
    return Response({"message": "User deleted successfully"}, status=status.HTTP_204_NO_CONTENT)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def user_detail(request, pk):
    """API to retrieve a specific user by ID."""
    try:
        user = CustomUser.objects.get(pk=pk)
        return Response(
            {
                "id": user.id,
                "user_id": user.user_id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "dob": user.dob,
                "gender": user.gender,
                "address": user.address,
                "address1": user.address1,
                "village_town_city": user.village_town_city,
                "state": user.state,
                "country": user.country,
                "of": user.of,
                "identity_number": user.identity_number,
                "proof_type": user.proof_type,
                "proof_type1": user.proof_type1,
                "id_number1": user.id_number1,
                "proof_type2": user.proof_type2,
                "id_number2": user.id_number2,
                "contact1": user.contact1,
                "contact2": user.contact2,
                "emergency_contact": user.emergency_contact,
                "role": user.role,
                "date_of_joining": user.date_of_joining,
                "is_active": user.is_active,
                "profile_pic": user.profile_pic.url if user.profile_pic else None,
            },
            status=status.HTTP_200_OK,
        )
    except CustomUser.DoesNotExist:
        return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def deactivate_user(request, pk):
    """API to deactivate a user (admin only)."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to deactivate users."}, status=status.HTTP_403_FORBIDDEN)

    try:
        user = CustomUser.objects.get(pk=pk)
    except CustomUser.DoesNotExist:
        return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

    # Check if user is already inactive
    if not user.is_active:
        return Response({"error": "User is already deactivated"}, status=status.HTTP_400_BAD_REQUEST)

    # Validate required fields
    data = request.data
    reason = data.get("reason")
    last_working_day = data.get("last_working_day")
    handover = data.get("handover")
    of = data.get("of", "")

    if not reason:
        return Response({"error": "Reason is required"}, status=status.HTTP_400_BAD_REQUEST)
    if not last_working_day:
        return Response({"error": "Last Working Day is required"}, status=status.HTTP_400_BAD_REQUEST)
    if not handover:
        return Response({"error": "Handover is required"}, status=status.HTTP_400_BAD_REQUEST)

    # Create deactivation record
    deactivation = UserDeactivation.objects.create(
        user=user,
        reason=reason,
        last_working_day=last_working_day,
        handover=handover,
        of=of,
        deactivated_by=request.user
    )

    # Deactivate the user
    user.is_active = False
    user.save()

    return Response(
        {
            "message": f"User {user.id} has been deactivated successfully.",
            "deactivation": {
                "id": deactivation.id,
                "user_id": user.id,
                "reason": deactivation.reason,
                "last_working_day": deactivation.last_working_day,
                "handover": deactivation.handover,
                "of": deactivation.of,
                "deactivated_at": deactivation.deactivated_at,
            }
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def user_deactivation_details(request, pk):
    """API to retrieve user details for deactivation form (admin only)."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to view this information."}, status=status.HTTP_403_FORBIDDEN)

    try:
        user = CustomUser.objects.get(pk=pk)
    except CustomUser.DoesNotExist:
        return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

    # Get assigned farms
    farm_users = FarmUser.objects.filter(user=user).select_related('farm')

    assigned_farms = "No farms assigned"
    if farm_users.exists():
        farm_count = farm_users.count()
        if farm_count == 1:
            assigned_farms = farm_users.first().farm.name
        else:
            assigned_farms = f"More than 1 farms ({farm_count} farms)"

    return Response(
        {
            "id": user.id,
            "user_id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role,
            "phone1": user.contact1,
            "assigned_farms": assigned_farms,
            "status": "Active" if user.is_active else "Inactive",
            "is_active": user.is_active,
        },
        status=status.HTTP_200_OK,
    )



@api_view(["POST"])
@permission_classes([IsAuthenticated])
def reactivate_user(request, pk):
    """API to reactivate a deactivated user (admin only)."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to reactivate users."}, status=status.HTTP_403_FORBIDDEN)

    try:
        user = CustomUser.objects.get(pk=pk)
    except CustomUser.DoesNotExist:
        return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

    # Check if user is already active
    if user.is_active:
        return Response({"error": "User is already active"}, status=status.HTTP_400_BAD_REQUEST)

    # Reactivate the user
    user.is_active = True
    user.save()

    return Response(
        {
            "message": f"User {user.id} has been reactivated successfully.",
            "user": {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "is_active": user.is_active,
            }
        },
        status=status.HTTP_200_OK,
    )


# ==================== ROLE PERMISSIONS MANAGEMENT ====================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_role_permissions(request):
    """API to list all role permissions (admin only)."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to view role permissions."}, status=status.HTTP_403_FORBIDDEN)

    # Get optional filters
    role = request.GET.get("role", None)
    category = request.GET.get("category", None)

    permissions = RolePermission.objects.all()

    if role:
        permissions = permissions.filter(role=role)
    if category:
        permissions = permissions.filter(category=category)

    serializer = RolePermissionSerializer(permissions, many=True)
    return Response({"permissions": serializer.data}, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_role_permissions_by_role(request, role):
    """API to get permissions for a specific role."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to view role permissions."}, status=status.HTTP_403_FORBIDDEN)

    permissions = RolePermission.objects.filter(role=role)
    serializer = RolePermissionSerializer(permissions, many=True)

    # Group permissions by category
    grouped_permissions = {}
    for perm in serializer.data:
        cat = perm['category']
        if cat not in grouped_permissions:
            grouped_permissions[cat] = []
        grouped_permissions[cat].append(perm)

    return Response({
        "role": role,
        "permissions": serializer.data,
        "grouped_permissions": grouped_permissions
    }, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_role_permission(request):
    """API to create a new role permission (admin only)."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to create role permissions."}, status=status.HTTP_403_FORBIDDEN)

    serializer = RolePermissionSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response({
            "message": "Role permission created successfully.",
            "permission": serializer.data
        }, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["PUT"])
@permission_classes([IsAuthenticated])
def update_role_permission(request, pk):
    """API to update an existing role permission (admin only)."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to update role permissions."}, status=status.HTTP_403_FORBIDDEN)

    try:
        permission = RolePermission.objects.get(pk=pk)
    except RolePermission.DoesNotExist:
        return Response({"error": "Permission not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = RolePermissionSerializer(permission, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response({
            "message": "Role permission updated successfully.",
            "permission": serializer.data
        }, status=status.HTTP_200_OK)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def delete_role_permission(request, pk):
    """API to delete a role permission (admin only)."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to delete role permissions."}, status=status.HTTP_403_FORBIDDEN)

    try:
        permission = RolePermission.objects.get(pk=pk)
    except RolePermission.DoesNotExist:
        return Response({"error": "Permission not found"}, status=status.HTTP_404_NOT_FOUND)

    permission.delete()
    return Response({"message": "Role permission deleted successfully."}, status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def bulk_update_role_permissions(request):
    """API to bulk update role permissions (admin only)."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to update role permissions."}, status=status.HTTP_403_FORBIDDEN)

    permissions_data = request.data.get("permissions", [])

    if not permissions_data:
        return Response({"error": "No permissions data provided"}, status=status.HTTP_400_BAD_REQUEST)

    updated_permissions = []
    errors = []

    for perm_data in permissions_data:
        perm_id = perm_data.get("id")

        if perm_id:
            # Update existing permission
            try:
                permission = RolePermission.objects.get(pk=perm_id)
                serializer = RolePermissionSerializer(permission, data=perm_data, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    updated_permissions.append(serializer.data)
                else:
                    errors.append({"id": perm_id, "errors": serializer.errors})
            except RolePermission.DoesNotExist:
                errors.append({"id": perm_id, "error": "Permission not found"})
        else:
            # Create new permission
            serializer = RolePermissionSerializer(data=perm_data)
            if serializer.is_valid():
                serializer.save()
                updated_permissions.append(serializer.data)
            else:
                errors.append({"data": perm_data, "errors": serializer.errors})

    return Response({
        "message": f"{len(updated_permissions)} permissions updated successfully.",
        "updated_permissions": updated_permissions,
        "errors": errors if errors else None
    }, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_user_permissions(request):
    """API to get permissions for the current logged-in user based on their role."""
    user = request.user

    if not user.is_active:
        return Response({
            "error": "Your account has been deactivated. Please contact your administrator."
        }, status=status.HTTP_403_FORBIDDEN)

    permissions = RolePermission.objects.filter(role=user.role)
    serializer = RolePermissionSerializer(permissions, many=True)

    # Group permissions by category for easier frontend consumption
    grouped_permissions = {}
    for perm in serializer.data:
        cat = perm['category']
        if cat not in grouped_permissions:
            grouped_permissions[cat] = []
        grouped_permissions[cat].append(perm)

    return Response({
        "user_role": user.role,
        "permissions": serializer.data,
        "grouped_permissions": grouped_permissions
    }, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def initialize_default_permissions(request):
    """API to initialize default permissions for all roles (admin only)."""
    if request.user.role != "admin":
        return Response({"error": "You are not authorized to initialize permissions."}, status=status.HTTP_403_FORBIDDEN)

    # Default permission structure based on your specification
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

    created_count = 0
    for role, categories in default_permissions.items():
        for category, perms in categories.items():
            # Check if permission already exists
            existing_perm = RolePermission.objects.filter(role=role, category=category, permission_name=category).first()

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
                created_count += 1

    return Response({
        "message": f"Default permissions initialized successfully. {created_count} permissions created."
    }, status=status.HTTP_200_OK)

