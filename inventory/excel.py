from datetime import datetime
from openpyxl import Workbook, load_workbook
from django.db import transaction

from .models import Asset
from .forms import AssetForm


# Defines the Excel columns.
EXCEL_FIELDS = (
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


# Creates an Excel workbook containing all assets.
def export_assets():
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Assets"

    sheet.append(EXCEL_FIELDS + ("status", "assigned_to"))

    for asset in Asset.objects.all():
        row = [
            getattr(asset, field)
            for field in EXCEL_FIELDS
        ]

        row.extend([
            asset.get_status_display(),
            str(asset.assigned_to or "")
        ])

        sheet.append(row)

        # Stores text as text, not as Excel formulas.
        for cell in sheet[sheet.max_row]:
            if isinstance(cell.value, str):
                cell.data_type = "s"

    return workbook


# Imports new assets from an Excel workbook.
@transaction.atomic
def import_assets(file):
    try:
        workbook = load_workbook(
            file,
            read_only=True,
            keep_links=False
        )
    except Exception as error:
        raise ValueError("Invalid Excel file.") from error

    try:
        sheet = workbook.active

        if sheet is None:
            raise ValueError("The Excel file has no worksheet.")

        if sheet.max_row and sheet.max_row > 1001:
            raise ValueError("Maximum 1000 assets per import.")

        rows = sheet.iter_rows(
            max_col=len(EXCEL_FIELDS),
            values_only=True
        )

        headers = next(rows, ())

        if headers != EXCEL_FIELDS:
            raise ValueError("Invalid Excel column structure.")

        count = 0

        for row_number, row in enumerate(rows, start=2):

            if row_number > 1001:
                raise ValueError("Maximum 1000 assets per import.")

            if all(value is None for value in row):
                continue

            data = dict(zip(EXCEL_FIELDS, row))

            if isinstance(data["purchase_date"], datetime):
                data["purchase_date"] = data["purchase_date"].date()

            form = AssetForm(data)

            if not form.is_valid():
                raise ValueError(
                    f"Row {row_number}: {form.errors.as_text()}"
                )

            form.save()
            count += 1

        return count

    finally:
        workbook.close()