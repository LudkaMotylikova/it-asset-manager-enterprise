from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST
from .models import Asset, Employee
from .forms import EmployeeForm, AssetForm, AssetAssignForm
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Sum, Q, Count, Value
from django.db.models.functions import Concat
from django.core.paginator import Paginator
from django.http import HttpResponse
from .excel import export_assets, import_assets

# Create views here.

# Asset.objects.count() -> class Asset(models.Model):
#                               objects = models.Manager()
# objects is Manager -> Manager is a class from Django that helps me to communicate with the db.
@login_required
@permission_required("inventory.view_asset", raise_exception=True)
def dashboard(request):
    assets = Asset.objects.all()

    total_assets = assets.count()
    assigned_assets = assets.filter(status=Asset.Status.ASSIGNED).count()
    available_assets = assets.filter(status=Asset.Status.AVAILABLE).count()
    retired_assets = assets.filter(status=Asset.Status.RETIRED).count()

    total_value = assets.aggregate(
        Sum("purchase_price", default=0)
    )["purchase_price__sum"]

    # Calculates the current value and depreciation of all assets.
    current_value = sum(asset.current_value for asset in assets)
    depreciation = total_value - current_value

    # Calculates the percentage of assigned active assets.
    active_assets = assigned_assets + available_assets
    utilization = round(assigned_assets / active_assets * 100) if active_assets else 0

    # Calculates the percentage of remaining asset value.
    value_percentage = round(current_value / total_value * 100) if total_value else 0

    context = {
        "title": "IT Asset Manager",
        "total_assets": total_assets,
        "assigned_assets": assigned_assets,
        "available_assets": available_assets,
        "retired_assets": retired_assets,
        "total_value": total_value,
        "current_value": current_value,
        "depreciation": depreciation,
        "utilization": utilization,
        "value_percentage": value_percentage,
        "assets": assets,
    }

    return render(request, "inventory/dashboard.html", context)

# Displays employees with search, filtering, sorting and pagination.
@login_required
@permission_required("inventory.view_employee", raise_exception=True)
def employees(request):
    search = request.GET.get("search", "")
    department = request.GET.get("department", "")
    sort = request.GET.get("sort", "last_name")

    # Adds calculated fields to each employee.
    employees = Employee.objects.annotate(
        asset_count=Count("assets"),
        search_name=Concat(
            "first_name", Value(" "), "last_name"
        )
    )

    # Searches by first name, last name, full name and email.
    if search:
        employees = employees.filter(
            Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(search_name__icontains=search)
            | Q(email__icontains=search)
        )

    # Filters employees by department.
    if department:
        employees = employees.filter(department=department)

    # Defines allowed sorting options.
    allowed_sorting = {
        "first_name": "first_name",
        "last_name": "last_name",
        "department": "department",
        "assets_desc": "-asset_count"
    }

    employees = employees.order_by(
        allowed_sorting.get(sort, "last_name"), "pk"
    )

    # Retrieves unique department names.
    departments = (
        Employee.objects
        .exclude(department="")
        .order_by("department")
        .values_list("department", flat=True)
        .distinct()
    )

    # Splits employees into pages.
    paginator = Paginator(employees, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "title": "Employee Management",
        "employees": page_obj.object_list,
        "departments": departments,
        "page_obj": page_obj,
        "search": search,
        "department": department,
        "sort": sort,
    }

    # Returns only the employee table for HTMX requests.
    if request.headers.get("HX-Request") == "true" and request.headers.get("HX-Boosted") != "true":
        return render(
            request, "inventory/employee_table.html", context
        )

    return render(request, "inventory/employees.html", context)

# Displays employee details and currently assigned assets.
@login_required
@permission_required("inventory.view_employee", raise_exception=True)
def employee_detail(request, pk):
    employee = get_object_or_404(Employee, pk=pk)

    context = {
        "title": "Employee Details",
        "employee": employee,
    }

    return render(
        request, "inventory/employee_detail.html", context
    )

# Displays all assets and filters them by name when a search is entered.
# HTMX request.GET.get("search", "") retrieves the value of the "search" parameter from the GET request.
# If the parameter is not present, it defaults to an empty string. 
# This allows the view to filter assets based on user input in a search field.

# Displays assets with search, filters, sorting and pagination.
@login_required
@permission_required("inventory.view_asset", raise_exception=True)
def assets(request):
    context = get_asset_context(request.GET)

    # Returns only the asset table for HTMX search requests.
    if request.headers.get("HX-Request") == "true" and request.headers.get("HX-Boosted") != "true":
        return render(request, "inventory/asset_table.html", context)

    return render(request, "inventory/assets.html", context)

# Filters, sorts and paginates assets.
def get_asset_context(params):
    search = params.get("search", "")
    category = params.get("category", "")
    status = params.get("status", "")
    sort = params.get("sort", "name")

    assets = Asset.objects.all()

    if search:
        assets = assets.filter(
            Q(name__icontains=search)
            | Q(asset_tag__icontains=search)
            | Q(serial_number__icontains=search)
            | Q(manufacturer__icontains=search)
        )

    if category:
        assets = assets.filter(category=category)

    if status:
        assets = assets.filter(status=status)

    allowed_sorting = {
        "name": "name",
        "price_asc": "purchase_price",
        "price_desc": "-purchase_price",
        "newest": "-purchase_date"
    }

    assets = assets.order_by(
        allowed_sorting.get(sort, "name"), "pk"
    )

    paginator = Paginator(assets, 20)
    page_obj = paginator.get_page(params.get("page"))

    return {
        "title": "Asset Management",
        "assets": page_obj.object_list,
        "page_obj": page_obj,
        "categories": Asset.Category.choices,
        "statuses": Asset.Status.choices,
        "search": search,
        "category": category,
        "status": status,
        "sort": sort,
    }

# form for employees
@login_required
@permission_required("inventory.add_employee", raise_exception=True)
def employee_create(request):
    if request.method == "POST":
        form = EmployeeForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("inventory:employees")
    else:
        form = EmployeeForm()

    context = {
        "title": "Add Employee",
        "form": form,
    }

    return render(request, "inventory/employee_form.html", context)

@login_required
@permission_required("inventory.change_employee", raise_exception=True)
def employee_update(request, pk):   # Primary key – ID of an employee
    employee = get_object_or_404(Employee, pk=pk)   # get_object_or_404 is searching employee in DB

    if request.method == "POST":
        form = EmployeeForm(request.POST, instance=employee)    # instance=employee is updating existing object (employee)

        if form.is_valid():
            form.save()
            return redirect("inventory:employees")
    else:
        form = EmployeeForm(instance=employee)

    context = {
        "title": "Edit Employee",
        "form": form,
    }

    return render(request, "inventory/employee_form.html", context)

@login_required
@permission_required("inventory.delete_employee", raise_exception=True)
def employee_delete(request, pk):
    employee = get_object_or_404(Employee, pk=pk)

    if request.method == "POST":
        employee.delete()
        return redirect("inventory:employees")

    context = {
        "title": "Delete Employee",
        "employee": employee,
    }

    return render(request, "inventory/employee_confirm_delete.html", context)

# form for assets
@login_required
@permission_required("inventory.add_asset", raise_exception=True)
def asset_create(request):
    if request.method == "POST":
        form = AssetForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("inventory:assets")
    else:
        form = AssetForm()

    context = {
        "title": "Add Asset",
        "form": form,
    }

    return render(request, "inventory/asset_form.html", context)

@login_required
@permission_required("inventory.change_asset", raise_exception=True)
def asset_update(request, pk):
    asset = get_object_or_404(Asset, pk=pk)

    if request.method == "POST":
        form = AssetForm(request.POST, instance=asset)

        if form.is_valid():
            form.save()
            return redirect("inventory:assets")
    else:
        form = AssetForm(instance=asset)

    context = {
        "title": "Edit Asset",
        "form": form,
    }

    return render(request, "inventory/asset_form.html", context)

@login_required
@permission_required("inventory.delete_asset", raise_exception=True)
def asset_delete(request, pk):
    asset = get_object_or_404(Asset, pk=pk)

    if request.method == "POST":
        asset.delete()
        return redirect("inventory:assets")

    context = {
        "title": "Delete Asset",
        "asset": asset,
    }

    return render(request, "inventory/asset_confirm_delete.html", context)

# Releases an asset and returns the updated table when using HTMX.
@login_required
@permission_required("inventory.change_asset", raise_exception=True)
@require_POST
def asset_release(request, pk):
    asset = get_object_or_404(Asset, pk=pk)

    try:
        asset.release()
        messages.success(request, "Asset released successfully.")
    except ValueError as error:
        messages.error(request, str(error))

    if request.headers.get("HX-Request") == "true":

        # Keeps the current filters after releasing an asset.
        context = get_asset_context(request.POST)

        # Includes success or error messages in the HTMX response.
        context["show_messages"] = True

        return render(request, "inventory/asset_table.html", context)

    return redirect("inventory:assets")

# Assigns an asset to the selected employee and handles errors.
@login_required
@permission_required("inventory.change_asset", raise_exception=True)
def asset_assign(request, pk):
    asset = get_object_or_404(Asset, pk=pk)

    if not asset.is_available:
        messages.error(request, "Asset is not available.")
        return redirect("inventory:assets")

    if request.method == "POST":
        form = AssetAssignForm(request.POST)

        if form.is_valid():
            try:
                employee = form.cleaned_data["employee"]
                asset.assign(employee)
                messages.success(request, "Asset assigned successfully.")
                return redirect("inventory:assets")
            except ValueError as error:
                messages.error(request, str(error))
    else:
        form = AssetAssignForm()

    context = {
        "title": "Assign Asset",
        "asset": asset,
        "form": form,
    }

    return render(request, "inventory/asset_assign.html", context)

# Retires an available asset.
@login_required
@permission_required("inventory.change_asset", raise_exception=True)
@require_POST
def asset_retire(request, pk):
    asset = get_object_or_404(Asset, pk=pk)

    try:
        asset.retire()
        messages.success(request, "Asset retired successfully.")
    except ValueError as error:
        messages.error(request, str(error))

    return redirect("inventory:assets")

# Displays detailed information about an asset.
@login_required
@permission_required("inventory.view_asset", raise_exception=True)
def asset_detail(request, pk):
    asset = get_object_or_404(Asset, pk=pk)

    context = {
        "title": "Asset Details",
        "asset": asset,
    }

    return render(request, "inventory/asset_detail.html", context)

# Downloads all assets as an Excel file.
@login_required
@permission_required("inventory.view_asset", raise_exception=True)
def asset_export(request):
    workbook = export_assets()

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    response["Content-Disposition"] = (
        'attachment; filename="assets.xlsx"'
    )

    workbook.save(response)

    return response


# Imports new assets from an uploaded Excel file.
@login_required
@permission_required("inventory.add_asset", raise_exception=True)
@require_POST
def asset_import(request):
    file = request.FILES.get("file")

    if not file or not file.name.lower().endswith(".xlsx"):
        messages.error(request, "Please select an Excel file.")
        return redirect("inventory:assets")

    if file.size > 5 * 1024 * 1024:
        messages.error(request, "Maximum file size is 5 MB.")
        return redirect("inventory:assets")

    try:
        count = import_assets(file)
        messages.success(
            request,
            f"{count} assets imported successfully."
        )

    except ValueError as error:
        messages.error(request, str(error))

    return redirect("inventory:assets")
