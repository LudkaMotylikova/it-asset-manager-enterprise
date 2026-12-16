from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO

from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command

from openpyxl import Workbook, load_workbook

from .models import Employee, Asset
from .excel import EXCEL_FIELDS, import_assets
from .valuation import (
    LaptopValuation,
    MonitorValuation,
    TabletValuation,
    ValuationFactory,
)


# Tests employee model functionality.
class EmployeeTests(TestCase):

    def test_full_name(self):
        employee = Employee(
            first_name="John",
            last_name="Smith"
        )

        self.assertEqual(employee.full_name, "John Smith")


# Tests asset model and assignment functionality.
class AssetTests(TestCase):

    def setUp(self):
        self.employee = Employee.objects.create(
            first_name="John",
            last_name="Smith",
            email="john@example.com",
            department="IT"
        )

        self.asset = Asset.objects.create(
            name="Dell Latitude",
            serial_number="TEST-001",
            category=Asset.Category.LAPTOP,
            purchase_price=Decimal("1200.00"),
            purchase_date=date(2020, 1, 1)
        )

    # Checks if the asset age is calculated correctly.
    def test_asset_age(self):
        expected_age = date.today().year - 2020

        self.assertEqual(self.asset.age, expected_age)

    # Checks if a new asset is available.
    def test_asset_availability(self):
        self.assertTrue(self.asset.is_available)

    # Checks if an asset can be assigned to an employee.
    def test_assign_asset(self):
        self.asset.assign(self.employee)
        self.asset.refresh_from_db()

        self.assertEqual(self.asset.assigned_to, self.employee)
        self.assertFalse(self.asset.is_available)

    # Checks if an asset can be released.
    def test_release_asset(self):
        self.asset.assign(self.employee)
        self.asset.release()
        self.asset.refresh_from_db()

        self.assertIsNone(self.asset.assigned_to)
        self.assertTrue(self.asset.is_available)

    # Prevents assigning an already assigned asset.
    def test_assign_unavailable_asset(self):
        self.asset.assign(self.employee)

        with self.assertRaises(ValueError):
            self.asset.assign(self.employee)

    # Prevents releasing an available asset.
    def test_release_available_asset(self):
        with self.assertRaises(ValueError):
            self.asset.release()


# Tests valuation strategies and the Factory Pattern.
class ValuationTests(SimpleTestCase):

    # Checks laptop depreciation.
    def test_laptop_valuation(self):
        valuation = LaptopValuation()

        result = valuation.calculate_value(
            Decimal("1000.00"), 2
        )

        self.assertEqual(result, Decimal("562.50"))

    # Checks monitor depreciation.
    def test_monitor_valuation(self):
        valuation = MonitorValuation()

        result = valuation.calculate_value(
            Decimal("1000.00"), 2
        )

        self.assertEqual(result, Decimal("810.00"))

    # Checks tablet depreciation.
    def test_tablet_valuation(self):
        valuation = TabletValuation()

        result = valuation.calculate_value(
            Decimal("1000.00"), 2
        )

        self.assertEqual(result, Decimal("490.00"))

    # Checks if the factory returns the correct valuation objects.
    def test_valuation_factory(self):
        self.assertIsInstance(
            ValuationFactory.get_valuation("LAPTOP"),
            LaptopValuation
        )

        self.assertIsInstance(
            ValuationFactory.get_valuation("MONITOR"),
            MonitorValuation
        )

        self.assertIsInstance(
            ValuationFactory.get_valuation("TABLET"),
            TabletValuation
        )

    # Checks the integration of the asset model and valuation factory.
    def test_asset_current_value(self):
        asset = Asset(
            category=Asset.Category.LAPTOP,
            purchase_price=Decimal("1200.00"),
            purchase_date=date(date.today().year - 2, 1, 1)
        )

        self.assertEqual(asset.current_value, Decimal("675.00"))


# Tests whether application pages load successfully.
class ViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username="testuser",
            password="TestPassword123!"
        )

        self.client.force_login(self.user)

    def test_dashboard_view(self):
        response = self.client.get(
            reverse("inventory:dashboard")
        )

        self.assertEqual(response.status_code, 200)

    def test_employees_view(self):
        response = self.client.get(
            reverse("inventory:employees")
        )

        self.assertEqual(response.status_code, 200)

    def test_assets_view(self):
        response = self.client.get(
            reverse("inventory:assets")
        )

        self.assertEqual(response.status_code, 200)

class AuthenticationTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username="testuser",
            password="TestPassword123!"
        )

    def test_login_page(self):
        response = self.client.get(reverse("login"))

        self.assertEqual(response.status_code, 200)

    def test_successful_login(self):
        response = self.client.post(reverse("login"), {
            "username": "testuser",
            "password": "TestPassword123!",
        })

        self.assertRedirects(
            response, reverse("inventory:dashboard")
        )

    def test_invalid_login(self):
        response = self.client.post(reverse("login"), {
            "username": "testuser",
            "password": "wrongpassword",
        })

        self.assertTrue(response.context["form"].errors)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("logout"))

        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_requires_post(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("logout"))

        self.assertEqual(response.status_code, 405)

    def test_protected_views(self):
        routes = [
            ("dashboard", []),
            ("employees", []),
            ("employee_create", []),
            ("employee_update", [1]),
            ("employee_delete", [1]),
            ("assets", []),
            ("asset_create", []),
            ("asset_update", [1]),
            ("asset_delete", [1]),
            ("asset_assign", [1]),
            ("asset_release", [1]),
            ("asset_detail", [1]),
            ("asset_retire", [1]),
            ("asset_export", []),
            ("asset_import", []),
            ("employee_detail", [1]),
        ]

        for name, args in routes:
            with self.subTest(view=name):
                url = reverse(f"inventory:{name}", args=args)
                response = self.client.get(url)

                self.assertRedirects(
                    response,
                    f"{reverse('login')}?next={url}"
                )

    def test_unauthenticated_post(self):
        url = reverse("inventory:asset_create")

        response = self.client.post(url, {
            "name": "Unauthorized asset",
        })

        self.assertRedirects(
            response, f"{reverse('login')}?next={url}"
        )

        self.assertEqual(Asset.objects.count(), 0)

    def test_htmx_authentication_redirect(self):
        response = self.client.get(
            reverse("inventory:assets"),
            headers={"HX-Request": "true"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["HX-Redirect"], reverse("login"))

# Tests role-based access control.
class AuthorizationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        call_command("setup_roles", verbosity=0)

        cls.admin = get_user_model().objects.create_user(
            username="administrator"
        )

        cls.manager = get_user_model().objects.create_user(
            username="manager"
        )

        cls.viewer = get_user_model().objects.create_user(
            username="viewer"
        )

        cls.admin.groups.add(
            Group.objects.get(name="Administrator")
        )

        cls.manager.groups.add(
            Group.objects.get(name="IT Manager")
        )

        cls.viewer.groups.add(
            Group.objects.get(name="Viewer")
        )

        cls.employee = Employee.objects.create(
            first_name="John",
            last_name="Smith",
            email="john@example.com",
            department="IT"
        )

        cls.asset = Asset.objects.create(
            name="Dell Latitude",
            serial_number="AUTH-001",
            category=Asset.Category.LAPTOP,
            purchase_price=Decimal("1200.00"),
            purchase_date=date(2020, 1, 1)
        )

    # Checks read access for all roles.
    def test_read_access(self):
        for user in [self.admin, self.manager, self.viewer]:
            self.client.force_login(user)

            for page in ["dashboard", "employees", "assets"]:
                with self.subTest(user=user.username, page=page):
                    response = self.client.get(
                        reverse(f"inventory:{page}")
                    )

                    self.assertEqual(response.status_code, 200)

    # Checks administrator permissions.
    def test_administrator_access(self):
        self.client.force_login(self.admin)

        routes = [
            ("employee_create", []),
            ("employee_update", [self.employee.pk]),
            ("employee_delete", [self.employee.pk]),
            ("asset_create", []),
            ("asset_update", [self.asset.pk]),
            ("asset_delete", [self.asset.pk]),
            ("asset_assign", [self.asset.pk]),
        ]

        for name, args in routes:
            with self.subTest(view=name):
                response = self.client.get(
                    reverse(f"inventory:{name}", args=args)
                )

                self.assertEqual(response.status_code, 200)

    # Checks manager permissions.
    def test_manager_access(self):
        self.client.force_login(self.manager)

        routes = [
            ("employee_create", []),
            ("employee_update", [self.employee.pk]),
            ("asset_create", []),
            ("asset_update", [self.asset.pk]),
            ("asset_assign", [self.asset.pk]),
        ]

        for name, args in routes:
            with self.subTest(view=name):
                response = self.client.get(
                    reverse(f"inventory:{name}", args=args)
                )

                self.assertEqual(response.status_code, 200)

    # Prevents managers from deleting records.
    def test_manager_cannot_delete(self):
        self.client.force_login(self.manager)

        routes = [
            ("employee_delete", [self.employee.pk]),
            ("asset_delete", [self.asset.pk]),
        ]

        for name, args in routes:
            with self.subTest(view=name):
                response = self.client.post(
                    reverse(f"inventory:{name}", args=args)
                )

                self.assertEqual(response.status_code, 403)

    # Prevents viewers from modifying records.
    def test_viewer_cannot_modify(self):
        self.client.force_login(self.viewer)

        routes = [
            ("employee_create", []),
            ("employee_update", [self.employee.pk]),
            ("employee_delete", [self.employee.pk]),
            ("asset_create", []),
            ("asset_update", [self.asset.pk]),
            ("asset_delete", [self.asset.pk]),
            ("asset_assign", [self.asset.pk]),
            ("asset_release", [self.asset.pk]),
            ("asset_retire", [self.asset.pk]),
            ("asset_import", []),
        ]

        for name, args in routes:
            with self.subTest(view=name):
                response = self.client.post(
                    reverse(f"inventory:{name}", args=args)
                )

                self.assertEqual(response.status_code, 403)

    # Checks that viewers cannot see action buttons.
    def test_viewer_interface(self):
        self.client.force_login(self.viewer)

        response = self.client.get(reverse("inventory:assets"))

        self.assertNotContains(response, "+ Add Asset")
        self.assertNotContains(response, ">Actions<")

        response = self.client.get(reverse("inventory:employees"))

        self.assertNotContains(response, "+ Add Employee")
        self.assertNotContains(response, ">Actions<")

    # Checks that managers can release assigned assets.
    def test_manager_can_release(self):
        self.asset.assign(self.employee)
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("inventory:asset_release", args=[self.asset.pk])
        )

        self.assertRedirects(
            response, reverse("inventory:assets")
        )

        self.asset.refresh_from_db()
        self.assertIsNone(self.asset.assigned_to)

            # Checks detail and export access for all roles.
    def test_detail_and_export_access(self):
        for user in [self.admin, self.manager, self.viewer]:
            self.client.force_login(user)

            with self.subTest(user=user.username):
                response = self.client.get(
                    reverse("inventory:asset_detail", args=[self.asset.pk])
                )
                self.assertEqual(response.status_code, 200)

                response = self.client.get(
                    reverse("inventory:asset_export")
                )
                self.assertEqual(response.status_code, 200)

    # Checks that managers can retire available assets.
    def test_manager_can_retire(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("inventory:asset_retire", args=[self.asset.pk])
        )

        self.assertRedirects(response, reverse("inventory:assets"))

        self.asset.refresh_from_db()
        self.assertEqual(self.asset.status, Asset.Status.RETIRED)

    # Checks that managers can access the import operation.
    def test_manager_import_access(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("inventory:asset_import")
        )

        self.assertRedirects(response, reverse("inventory:assets"))

        # Checks employee detail access for all roles.
    def test_employee_detail_access(self):
        for user in [self.admin, self.manager, self.viewer]:
            self.client.force_login(user)

            with self.subTest(user=user.username):
                response = self.client.get(
                    reverse(
                        "inventory:employee_detail",
                        args=[self.employee.pk]
                    )
                )

                self.assertEqual(response.status_code, 200)

# Tests the asset lifecycle and business validation.
class AssetLifecycleTests(TestCase):

    def setUp(self):
        self.employee = Employee.objects.create(
            first_name="John",
            last_name="Smith",
            email="john@example.com",
            department="IT"
        )

        self.asset = Asset.objects.create(
            name="Dell Laptop",
            asset_tag="IT-001",
            serial_number="LIFE-001",
            category=Asset.Category.LAPTOP,
            purchase_price=Decimal("1200.00"),
            purchase_date=date(2025, 1, 1)
        )

    # Checks the default status of a new asset.
    def test_default_status(self):
        self.assertEqual(
            self.asset.status, Asset.Status.AVAILABLE
        )

    # Checks the status after assignment.
    def test_assigned_status(self):
        self.asset.assign(self.employee)
        self.asset.refresh_from_db()

        self.assertEqual(
            self.asset.status, Asset.Status.ASSIGNED
        )

    # Checks the status after release.
    def test_released_status(self):
        self.asset.assign(self.employee)
        self.asset.release()
        self.asset.refresh_from_db()

        self.assertEqual(
            self.asset.status, Asset.Status.AVAILABLE
        )

    # Checks whether an available asset can be retired.
    def test_retire_asset(self):
        self.asset.retire()
        self.asset.refresh_from_db()

        self.assertEqual(
            self.asset.status, Asset.Status.RETIRED
        )
        self.assertFalse(self.asset.is_available)

    # Prevents assigning a retired asset.
    def test_assign_retired_asset(self):
        self.asset.retire()

        with self.assertRaises(ValueError):
            self.asset.assign(self.employee)

    # Prevents retiring an assigned asset.
    def test_retire_assigned_asset(self):
        self.asset.assign(self.employee)

        with self.assertRaises(ValueError):
            self.asset.retire()

    # Rejects purchase dates in the future.
    def test_future_purchase_date(self):
        self.asset.purchase_date = date.today() + timedelta(days=1)

        with self.assertRaises(ValidationError):
            self.asset.full_clean()

    # Rejects duplicate asset tags.
    def test_duplicate_asset_tag(self):
        duplicate = Asset(
            name="Another Laptop",
            asset_tag=self.asset.asset_tag,
            serial_number="LIFE-002",
            category=Asset.Category.LAPTOP,
            purchase_price=Decimal("900.00"),
            purchase_date=date(2025, 1, 1)
        )

        with self.assertRaises(ValidationError):
            duplicate.full_clean()

    # Rejects an assigned status without an employee.
    def test_assigned_without_employee(self):
        self.asset.status = Asset.Status.ASSIGNED

        with self.assertRaises(ValidationError):
            self.asset.full_clean()

    # Rejects an available status with an employee.
    def test_available_with_employee(self):
        self.asset.assigned_to = self.employee

        with self.assertRaises(ValidationError):
            self.asset.full_clean()

# Tests assignment history and automatic asset release.
class AssignmentHistoryTests(TestCase):

    def setUp(self):
        self.employee = Employee.objects.create(
            first_name="John",
            last_name="Smith",
            email="john@example.com",
            department="IT"
        )

        self.asset = Asset.objects.create(
            name="Dell Laptop",
            serial_number="HISTORY-001",
            category=Asset.Category.LAPTOP,
            purchase_price=Decimal("1200.00"),
            purchase_date=date(2025, 1, 1)
        )

    # Checks history creation after assignment.
    def test_assignment_history_created(self):
        self.asset.assign(self.employee)

        history = self.asset.assignment_history.get()

        self.assertEqual(history.employee_name, "John Smith")
        self.assertIsNotNone(history.assigned_at)
        self.assertIsNone(history.released_at)

    # Checks history update after release.
    def test_assignment_history_released(self):
        self.asset.assign(self.employee)
        self.asset.release()

        history = self.asset.assignment_history.get()

        self.assertIsNotNone(history.released_at)

    # Checks whether multiple assignments are recorded.
    def test_multiple_assignments(self):
        self.asset.assign(self.employee)
        self.asset.release()
        self.asset.assign(self.employee)

        self.assertEqual(
            self.asset.assignment_history.count(), 2
        )

        self.assertEqual(
            self.asset.assignment_history.filter(
                released_at__isnull=True
            ).count(), 1
        )

    # Checks automatic release when an employee is deleted.
    def test_employee_deletion(self):
        self.asset.assign(self.employee)
        self.employee.delete()

        self.asset.refresh_from_db()

        self.assertIsNone(self.asset.assigned_to)
        self.assertEqual(
            self.asset.status, Asset.Status.AVAILABLE
        )

        history = self.asset.assignment_history.get()

        self.assertEqual(history.employee_name, "John Smith")
        self.assertIsNotNone(history.released_at)

# Tests asset details, search, filters and pagination.
class AssetListTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username="listuser",
            password="TestPassword123!"
        )

        self.client.force_login(self.user)

        self.laptop = Asset.objects.create(
            name="Dell Laptop",
            serial_number="LIST-001",
            manufacturer="Dell",
            category=Asset.Category.LAPTOP,
            purchase_price=Decimal("1200.00"),
            purchase_date=date(2025, 1, 1)
        )

        self.monitor = Asset.objects.create(
            name="Office Monitor",
            serial_number="LIST-002",
            manufacturer="Samsung",
            category=Asset.Category.MONITOR,
            purchase_price=Decimal("300.00"),
            purchase_date=date(2025, 1, 1)
        )

    # Checks the asset detail page.
    def test_asset_detail(self):
        response = self.client.get(
            reverse("inventory:asset_detail", args=[self.laptop.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["asset"], self.laptop)

    # Checks search by manufacturer.
    def test_search_manufacturer(self):
        response = self.client.get(
            reverse("inventory:assets"),
            {"search": "Samsung"}
        )

        self.assertEqual(
            list(response.context["assets"]), [self.monitor]
        )

    # Checks search by serial number.
    def test_search_serial_number(self):
        response = self.client.get(
            reverse("inventory:assets"),
            {"search": "LIST-001"}
        )

        self.assertEqual(
            list(response.context["assets"]), [self.laptop]
        )

    # Checks category filtering.
    def test_category_filter(self):
        response = self.client.get(
            reverse("inventory:assets"),
            {"category": "LAPTOP"}
        )

        self.assertEqual(
            list(response.context["assets"]), [self.laptop]
        )

    # Checks status filtering.
    def test_status_filter(self):
        self.monitor.retire()

        response = self.client.get(
            reverse("inventory:assets"),
            {"status": "RETIRED"}
        )

        self.assertEqual(
            list(response.context["assets"]), [self.monitor]
        )

    # Checks sorting by purchase price.
    def test_price_sorting(self):
        response = self.client.get(
            reverse("inventory:assets"),
            {"sort": "price_asc"}
        )

        self.assertEqual(
            list(response.context["assets"]),
            [self.monitor, self.laptop]
        )

    # Checks pagination with more than 20 assets.
    def test_pagination(self):
        for number in range(20):
            Asset.objects.create(
                name=f"Test Asset {number}",
                serial_number=f"PAGE-{number}",
                category=Asset.Category.LAPTOP,
                purchase_price=Decimal("500.00"),
                purchase_date=date(2025, 1, 1)
            )

        response = self.client.get(
            reverse("inventory:assets")
        )

        self.assertEqual(
            len(response.context["assets"]), 20
        )

        self.assertEqual(
            response.context["page_obj"].paginator.num_pages, 2
        )

        response = self.client.get(
            reverse("inventory:assets"),
            {"page": 2}
        )

        self.assertEqual(
            len(response.context["assets"]), 2
        )

# Tests Excel import, export and transaction rollback.
class ExcelTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username="exceluser",
            password="TestPassword123!"
        )

        self.client.force_login(self.user)

    # Creates an Excel file in memory for testing.
    def create_excel_file(self, rows):
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(EXCEL_FIELDS)

        for row in rows:
            sheet.append(row)

        file = BytesIO()
        workbook.save(file)
        workbook.close()
        file.seek(0)

        return file

    # Creates a valid Excel data row.
    def create_asset_row(self, serial_number):
        return (
            "Test Laptop",
            f"IT-{serial_number}",
            serial_number,
            "Dell",
            "Latitude",
            "LAPTOP",
            "Office",
            1200,
            date(2025, 1, 1),
            "Test asset"
        )

    # Checks successful Excel import.
    def test_excel_import(self):
        file = self.create_excel_file([
            self.create_asset_row("EXCEL-001")
        ])

        count = import_assets(file)

        self.assertEqual(count, 1)

        self.assertTrue(
            Asset.objects.filter(
                serial_number="EXCEL-001"
            ).exists()
        )

    # Rejects duplicate serial numbers.
    def test_duplicate_import(self):
        row = self.create_asset_row("EXCEL-002")

        import_assets(self.create_excel_file([row]))

        with self.assertRaises(ValueError):
            import_assets(self.create_excel_file([row]))

        self.assertEqual(Asset.objects.count(), 1)

    # Rejects future purchase dates.
    def test_future_date_import(self):
        row = list(self.create_asset_row("EXCEL-003"))
        row[8] = date.today() + timedelta(days=1)

        file = self.create_excel_file([row])

        with self.assertRaises(ValueError):
            import_assets(file)

        self.assertEqual(Asset.objects.count(), 0)

    # Checks that failed imports roll back previous changes.
    def test_import_rollback(self):
        valid_row = self.create_asset_row("EXCEL-004")

        invalid_row = list(
            self.create_asset_row("EXCEL-005")
        )
        invalid_row[0] = ""

        file = self.create_excel_file([
            valid_row,
            invalid_row
        ])

        with self.assertRaises(ValueError):
            import_assets(file)

        self.assertEqual(Asset.objects.count(), 0)

    # Checks the Excel download and exported data.
    def test_excel_export(self):
        Asset.objects.create(
            name="Dell Laptop",
            serial_number="EXPORT-001",
            category=Asset.Category.LAPTOP,
            purchase_price=Decimal("1200.00"),
            purchase_date=date(2025, 1, 1)
        )

        response = self.client.get(
            reverse("inventory:asset_export")
        )

        self.assertEqual(response.status_code, 200)

        workbook = load_workbook(BytesIO(response.content))

        try:
            sheet = workbook.active

            self.assertEqual(sheet["A2"].value, "Dell Laptop")
            self.assertEqual(sheet["C2"].value, "EXPORT-001")
        finally:
            workbook.close()

# Tests employee details, search, filtering, sorting and pagination.
class EmployeeListTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username="employeetest",
            password="TestPassword123!"
        )

        self.client.force_login(self.user)

        self.john = Employee.objects.create(
            first_name="John",
            last_name="Smith",
            email="john@example.com",
            department="IT"
        )

        self.emma = Employee.objects.create(
            first_name="Emma",
            last_name="Brown",
            email="emma@example.com",
            department="Finance"
        )

        self.asset = Asset.objects.create(
            name="Dell Laptop",
            serial_number="EMP-001",
            category=Asset.Category.LAPTOP,
            purchase_price=Decimal("1200.00"),
            purchase_date=date(2025, 1, 1)
        )

        self.asset.assign(self.john)

    # Checks search by first name, last name, full name and email.
    def test_employee_search(self):
        for search in ["John", "Smith", "John Smith", "john@example.com"]:
            with self.subTest(search=search):
                response = self.client.get(
                    reverse("inventory:employees"),
                    {"search": search}
                )

                self.assertEqual(
                    list(response.context["employees"]),
                    [self.john]
                )

    # Checks department filtering.
    def test_department_filter(self):
        response = self.client.get(
            reverse("inventory:employees"),
            {"department": "Finance"}
        )

        self.assertEqual(
            list(response.context["employees"]),
            [self.emma]
        )

    # Checks sorting by first name.
    def test_employee_sorting(self):
        response = self.client.get(
            reverse("inventory:employees"),
            {"sort": "first_name"}
        )

        self.assertEqual(
            list(response.context["employees"]),
            [self.emma, self.john]
        )

    # Checks unique department values.
    def test_unique_departments(self):
        Employee.objects.create(
            first_name="Peter",
            last_name="Wilson",
            email="peter@example.com",
            department="IT"
        )

        response = self.client.get(
            reverse("inventory:employees")
        )

        self.assertEqual(
            list(response.context["departments"]),
            ["Finance", "IT"]
        )

    # Checks assigned asset counts and sorting.
    def test_asset_count(self):
        response = self.client.get(
            reverse("inventory:employees"),
            {"sort": "assets_desc"}
        )

        employees = list(response.context["employees"])

        self.assertEqual(employees[0], self.john)
        self.assertEqual(employees[0].asset_count, 1)
        self.assertEqual(employees[1].asset_count, 0)

    # Checks the asset count after releasing an asset.
    def test_asset_count_after_release(self):
        self.asset.release()

        response = self.client.get(
            reverse("inventory:employees"),
            {"search": "John Smith"}
        )

        employee = list(response.context["employees"])[0]

        self.assertEqual(employee.asset_count, 0)

    # Checks employee details and assigned assets.
    def test_employee_detail(self):
        response = self.client.get(
            reverse("inventory:employee_detail", args=[self.john.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["employee"], self.john)
        self.assertContains(response, self.asset.name)

        self.assertEqual(
            list(response.context["employee"].assets.all()),
            [self.asset]
        )

    # Checks pagination with more than 20 employees.
    def test_employee_pagination(self):
        for number in range(20):
            Employee.objects.create(
                first_name="Test",
                last_name=f"Employee {number}",
                email=f"employee{number}@example.com",
                department="IT"
            )

        response = self.client.get(
            reverse("inventory:employees")
        )

        self.assertEqual(
            len(response.context["employees"]), 20
        )

        response = self.client.get(
            reverse("inventory:employees"),
            {"page": 2}
        )

        self.assertEqual(
            len(response.context["employees"]), 2
        )

    