MOVEMENT_TYPES = [
    ("import_to_jafza", "Import to JAFZA"),
    ("jafza_to_mainland", "JAFZA to Mainland"),
    ("mainland_to_jafza", "Mainland to JAFZA"),
    ("jafza_to_export", "JAFZA to Export"),
]

BOE_TYPES = [
    ("jafza_to_export", "JAFZA to Export"),
    ("jafza_to_import", "JAFZA Import"),
]

AUDIT_MOVEMENT_DIRECTIONS = [
    ("inward", "Inward"),
    ("outward", "Outward"),
]

BOE_DIRECTIONS = [
    ("import", "Import"),
    ("export", "Export"),
]

GATEPASS_TYPES = [
    ("mainland_to_jafza", "Mainland to JAFZA"),
    ("jafza_to_mainland", "JAFZA to Mainland"),
]

GATEPASS_MOVEMENT_DIRECTIONS = [
    ("inward", "Inward"),
    ("outward", "Outward"),
]

SHIPMENT_TYPES = [
    ("export_sea", "Export by Sea"),
    ("export_land", "Export by Land"),
    ("export_air", "Export by Air"),
    ("import_sea", "Import by Sea"),
    ("import_land", "Import by Land"),
    ("import_air", "Import by Air"),
]

INWARD_MOVEMENT_TYPES = {"import_to_jafza", "mainland_to_jafza"}
OUTWARD_MOVEMENT_TYPES = {"jafza_to_mainland", "jafza_to_export"}

IMPORT_BOE_TYPES = {"jafza_to_import"}
EXPORT_BOE_TYPES = {"jafza_to_export"}

INWARD_GATEPASS_TYPES = {"mainland_to_jafza"}
OUTWARD_GATEPASS_TYPES = {"jafza_to_mainland"}

LEGACY_AUDIT_MOVEMENT_TYPE_DIRECTIONS = {
    "import_to_jafza": "inward",
    "mainland_to_jafza": "inward",
    "jafza_to_mainland": "outward",
    "jafza_to_export": "outward",
}

LEGACY_BOE_TYPE_DIRECTIONS = {
    "jafza_to_import": "import",
    "jafza_to_export": "export",
}

LEGACY_GATEPASS_TYPE_DIRECTIONS = {
    "mainland_to_jafza": "inward",
    "jafza_to_mainland": "outward",
}


def get_movement_quantity_values(movement_type, quantity):
    quantity = abs(quantity or 0.0)
    direction = get_audit_movement_direction(movement_type)
    return {
        "inward_qty": quantity if direction == "inward" else 0.0,
        "outward_qty": quantity if direction == "outward" else 0.0,
    }


def get_boe_quantity_values(boe_type, quantity):
    quantity = abs(quantity or 0.0)
    direction = get_boe_direction(boe_type)
    return {
        "inward_qty": quantity if direction == "import" else 0.0,
        "outward_qty": quantity if direction == "export" else 0.0,
    }


def get_audit_movement_direction(movement_type):
    if not movement_type:
        return "outward"
    movement_direction = getattr(movement_type, "movement_direction", False)
    if movement_direction:
        return movement_direction
    if movement_type in ("inward", "outward"):
        return movement_type
    return LEGACY_AUDIT_MOVEMENT_TYPE_DIRECTIONS.get(movement_type, "outward")


def get_boe_direction(boe_type):
    if not boe_type:
        return "export"
    boe_direction = getattr(boe_type, "boe_direction", False)
    if boe_direction:
        return boe_direction
    if boe_type in ("import", "export"):
        return boe_type
    return LEGACY_BOE_TYPE_DIRECTIONS.get(boe_type, "export")


def get_gatepass_movement_type(gatepass_type):
    if not gatepass_type:
        return "outward"
    movement_direction = getattr(gatepass_type, "movement_direction", False)
    if movement_direction:
        return movement_direction
    if gatepass_type in ("inward", "outward"):
        return gatepass_type
    return LEGACY_GATEPASS_TYPE_DIRECTIONS.get(gatepass_type, "outward")


def get_shipment_direction(shipment_type):
    if shipment_type and shipment_type.startswith("export_"):
        return "export"
    return "import"
