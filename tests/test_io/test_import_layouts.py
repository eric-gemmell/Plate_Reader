import plate_reader as pr

FILES_DIR = "tests/files"


def test_load_ssm1_layout():
    layout = pr.import_excel_layout(f"{FILES_DIR}/SSM_1_layout.xlsx")
    assert isinstance(layout, pr.PlateLayout)


def test_load_glcnac_layout():
    layout = pr.import_excel_layout(f"{FILES_DIR}/GlcNAc_plate4_layout.xlsx")
    assert isinstance(layout, pr.PlateLayout)


def test_import_layout_ssm1():
    layout = pr.import_layout(f"{FILES_DIR}/SSM_1_layout.xlsx")
    assert isinstance(layout, pr.PlateLayout)


def test_import_layout_glcnac():
    layout = pr.import_layout(f"{FILES_DIR}/GlcNAc_plate4_layout.xlsx")
    assert isinstance(layout, pr.PlateLayout)
