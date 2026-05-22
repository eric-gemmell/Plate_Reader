import plate_reader as pr


def test_assay_config_importable_from_top_level():
    pr.AssayConfig(
        blank_absorption=0.042,
        unit_absorption=10.801,
        volume=200.0,
        absorption_cutoff=3,
    )


def test_assay_config_fields():
    config = pr.AssayConfig(
        blank_absorption=0.042,
        unit_absorption=10.801,
        volume=200.0,
        absorption_cutoff=3,
    )
    assert config.blank_absorption == 0.042
    assert config.unit_absorption == 10.801
    assert config.volume == 200.0
    assert config.absorption_cutoff == 3
