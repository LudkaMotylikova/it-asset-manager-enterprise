from datetime import date
from django import forms
from .models import Employee, Asset


class EmployeeForm(forms.ModelForm):    # forms.ModelForm -> parent Django class
    class Meta: # Meta class is used to define metadata for the form, such as the model it is associated with and the fields to include in the form.
        model = Employee    # from the model Employee I create the form
        fields = (
            "first_name",
            "last_name",
            "email",
            "department"
        )

class AssetForm(forms.ModelForm):
    class Meta:
        model = Asset
        fields = (
            "name",
            "asset_tag",
            "serial_number",
            "manufacturer",
            "model_name",
            "category",
            "location",
            "purchase_price",
            "purchase_date",
            "notes"
        )

        widgets = {
            "purchase_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"type": "date"}
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["purchase_date"].widget.attrs["max"] = date.today().isoformat()

# Form for assigning an asset to an existing employee.
# Loads all employees from the database into a dropdown list.
class AssetAssignForm(forms.Form):
    employee = forms.ModelChoiceField(
        queryset=Employee.objects.all()
    )