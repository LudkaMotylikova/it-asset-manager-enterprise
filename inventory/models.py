from django.db import models
from datetime import date
from .valuation import ValuationFactory
from django.core.exceptions import ValidationError
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from django.utils import timezone
from django.db import transaction

# Employee inherites from the base model class
# Models are used to define the structure of the database tables and the fields they contain. Each model corresponds to a single table in the database, and each attribute of the model represents a column in that table.
class Employee(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True) # Unique email field
    department = models.CharField(max_length=100)

    # decorator that allows you to define a method that can be accessed like an attribute. In this case, it allows me to get the full name of the employee by accessing the full_name property.
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    # The __str__ method is a special method that is used to define the string representation of an object. In this case, it returns the full name of the employee when the object is printed or converted to a string.
    def __str__(self):
        return self.full_name

# ////////////////////////////////////////////////////////////////////////////

class Asset(models.Model):

    class Category(models.TextChoices):
        LAPTOP = "LAPTOP", "Laptop"
        MONITOR = "MONITOR", "Monitor"
        TABLET = "TABLET", "Tablet"

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        ASSIGNED = "ASSIGNED", "Assigned"
        RETIRED = "RETIRED", "Retired"

    name = models.CharField(max_length=150)
    serial_number = models.CharField(max_length=100, unique=True)
    category = models.CharField(
        max_length=20,
        choices=Category.choices
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE
    )
    purchase_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    purchase_date = models.DateField()

    # Extended asset information
    asset_tag = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True
    )

    manufacturer = models.CharField(max_length=100, blank=True)
    model_name = models.CharField(max_length=100, blank=True)
    location = models.CharField(max_length=150, blank=True)
    notes = models.TextField(blank=True)

    # Record timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # asset.assigned_to.full_name & employee.assets.all()
    assigned_to = models.ForeignKey(    # ForeignKey is a field that creates a many-to-one relationship between the Asset model and the Employee model. It means that each asset can be assigned to one employee, but an employee can have multiple assets assigned to them.
        Employee,
        on_delete=models.SET_NULL,  # on_delete=models.SET_NULL means that if the related Employee object is deleted, the assigned_to field in the Asset model will be set to NULL. Not assigned to anyone (yet).
        null=True,
        blank=True,
        related_name="assets"
    )

    # Business validation for the asset.
    # Business validation for the asset.
    def clean(self):
        super().clean() # clean method - to perform any additional validation defined in the parent class (models.Model). This ensures that any built-in validation logic is executed before the custom validation logic in the Asset model.

        if self.purchase_date and self.purchase_date > date.today():
            raise ValidationError({
                "purchase_date": "Purchase date cannot be in the future."
            })
        # Ak je zariadenie v stave ASSIGNED a nemá zamestnanca, vyvolám chybu
        if self.status == self.Status.ASSIGNED and not self.assigned_to_id:
            raise ValidationError({
                "assigned_to": "An assigned asset must have an employee."
            })
        # Ak zariadenie nemá stav ASSIGNED, ale má zamestnanca, vyvolám chybu.
        if self.status != self.Status.ASSIGNED and self.assigned_to_id:
            raise ValidationError({
                "status": "An asset with an employee must be assigned."
            })

    @property
    def is_available(self):
        return self.status == self.Status.AVAILABLE

    def __str__(self):
        return self.name

    @property
    def age(self):
        today = date.today()

        years = today.year - self.purchase_date.year

        if (today.month, today.day) < (
            self.purchase_date.month, self.purchase_date.day
        ):
            years -= 1

        return max(0, years)

    @property
    def current_value(self):
        valuation = ValuationFactory.get_valuation(self.category)

        return round(
            valuation.calculate_value(self.purchase_price, self.age), 2
        )

    # Encapsulation: the object manages its own data
    # and controls how it can be modified.

    # Ensures that the asset assignment and history record
    # are saved together. If an error occurs, both database
    # changes are rolled back.
    @transaction.atomic
    def assign(self, employee):
        if not self.is_available:
            raise ValueError("Asset is not available.")

        self.assigned_to = employee
        self.status = self.Status.ASSIGNED
        self.save(update_fields=["assigned_to", "status", "updated_at"])

        AssignmentHistory.objects.create(
            asset=self,
            employee_name=employee.full_name
        )
    # Ensures that the asset release and history update
    # are saved together. If an error occurs, both database
    # changes are rolled back.
    @transaction.atomic
    def release(self):
        if self.status != self.Status.ASSIGNED:
            raise ValueError("Asset is not assigned.")

        self.assigned_to = None
        self.status = self.Status.AVAILABLE
        self.save(update_fields=["assigned_to", "status", "updated_at"])

        self.assignment_history.filter(
            released_at__isnull=True
        ).update(released_at=timezone.now())

    def retire(self):
        if not self.is_available:
            raise ValueError("Only available assets can be retired.")

        self.status = self.Status.RETIRED
        self.save(update_fields=["status", "updated_at"])

# Automatically release assets before deleting an employee.
@receiver(pre_delete, sender=Employee)  # sygnal pre_delete
def release_employee_assets(sender, instance, **kwargs):
    for asset in instance.assets.all():
        asset.release()

# Stores the assignment history of an asset.
class AssignmentHistory(models.Model):
    asset = models.ForeignKey(
        Asset,
        on_delete=models.CASCADE,
        related_name="assignment_history"
    )

    employee_name = models.CharField(max_length=201)
    assigned_at = models.DateTimeField(auto_now_add=True)
    released_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-assigned_at"]

    def __str__(self):
        return f"{self.asset.name} - {self.employee_name}"